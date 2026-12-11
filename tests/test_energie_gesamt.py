"""Gesamttest: Programm + Huawei-Simulator + K40-Simulator + MQTT-Testbroker + Messstellen per MQTT.

Prüft das Zusammenspiel: Seiten und Bereichs-Navigation, Energiefluss aus allen Quellen,
Energie-Topics per MQTT, Tarif-Namen, Schutz vor fremden Seiten, Topic-Suche, Heizung,
Import der alten Einstellungen (inkl. sicherem Zustand und PIN-Pflicht). Laufzeit ca. 1 min.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from mini_broker import MiniBroker  # noqa: E402
from solar.mqtt import MqttConnection, parse_packets, parse_publish  # noqa: E402

PY = sys.executable


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Gesamt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ed-test-")
        cls.web, cls.mb, cls.ka, cls.kd = free_port(), free_port(), free_port(), free_port()
        cls.procs, cls.logs = [], []
        cls.broker = MiniBroker().start()
        cls.start([PY, os.path.join(ROOT, "tools", "huawei_simulator.py"), "--port", str(cls.mb), "--sn", "HV2311111111"], "sim")
        cls.start([PY, os.path.join(ROOT, "tools", "k40_simulator.py"), "--auth-port", str(cls.ka), "--daten-port",
                   str(cls.kd), "--http", "--knopf-immer"], "k40")
        app_dir = os.path.join(cls.tmp, "app")
        shutil.copytree(ROOT, app_dir, ignore=shutil.ignore_patterns("tests", ".git", "daten", "config.json", "__pycache__",
                                                                      "offline_build_kit", "docs"))
        cfg = {"web": {"port": cls.web}, "mqtt": {"aktiv": True, "host": "127.0.0.1", "port": cls.broker.port},
               "solar": {"wechselrichter": {"host": "127.0.0.1", "port": cls.mb, "intervall_s": 2, "verbindungs_pause_s": 0.2}},
               "waermepumpe": {"gateway": {"host": "127.0.0.1", "auth_port": cls.ka, "daten_port": cls.kd, "tls": False,
                                           "intervall_s": 5, "langsam_s": 10}},
               "energie": {"mqtt": {"intervall_s": 2},
                           "messstellen": {"wp_innen": {"topic": "t/wp_innen/Power"},
                                           "wp_aussen": {"topic": "t/wp_aussen/emdata", "json_pfad": "total_act_power"}},
                           "tarife": {"haus": {"name": "Tibber"}, "wp": {"name": "SimplyGreen"}}}}
        with open(os.path.join(app_dir, "config.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f)
        cls.app_dir = app_dir
        cls.app_log = open(os.path.join(cls.tmp, "app.log"), "w", encoding="utf-8")
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8",
                   HSD_URL_ENERGYCHARTS="http://127.0.0.1:9/x", HSD_URL_AWATTAR_DE="http://127.0.0.1:9/x",
                   HSD_URL_OPENMETEO="http://127.0.0.1:9/x", HSD_URL_GEOCODING="http://127.0.0.1:9/x")
        cls.app = subprocess.Popen([PY, "app.py"], cwd=app_dir, env=env, stdout=cls.app_log, stderr=subprocess.STDOUT)
        cls.procs.append(cls.app)
        # Messstellen „senden“ in einem eigenen Thread
        cls._stop = threading.Event()
        cls.sender = threading.Thread(target=cls._senden, daemon=True)
        cls.sender.start()
        # Empfänger für die Energie-Topics
        cls.empfangen = {}
        cls.empf = threading.Thread(target=cls._empfangen, daemon=True)
        cls.empf.start()
        cls.wait(lambda: cls.get("/api/data")["status"]["solar"]["verbunden"], 30, "Wechselrichter")

    @classmethod
    def tearDownClass(cls):
        cls._stop.set()
        for p in cls.procs:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
        cls.app_log.close()
        for f in cls.logs:
            f.close()
        cls.broker.stop()
        if not os.environ.get("ED_TEST_BEHALTEN"):
            shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def _senden(cls):
        conn = None
        while not cls._stop.is_set():
            try:
                if conn is None:
                    conn = MqttConnection("127.0.0.1", cls.broker.port, "test-sender")
                    conn.connect()
                conn.publish("t/wp_innen/Power", "3150.0")
                conn.publish("t/wp_aussen/emdata", json.dumps({"id": 0, "total_act_power": 1200.5}))
                conn.publish("homematic/keller/fbh-eg/json", json.dumps(
                    {"name": "FBH EG", "raum": "Keller", "bad/ventil": 60, "flur/ventil": 20, "modell": "HmIP-FAL230-C6"}))
            except OSError:
                conn = None
            time.sleep(1)

    @classmethod
    def _empfangen(cls):
        while not cls._stop.is_set():
            try:
                conn = MqttConnection("127.0.0.1", cls.broker.port, "test-empf")
                conn.connect()
                conn.subscribe(["energie/#"])
                conn.sock.settimeout(0.5)
                buf = b""
                while not cls._stop.is_set():
                    try:
                        d = conn.sock.recv(65536)
                        if not d:
                            break
                        buf += d
                        pk, buf = parse_packets(buf)
                        for h, b in pk:
                            if h >> 4 == 3:
                                t, p, _q, _i = parse_publish(h, b)
                                cls.empfangen[t] = p.decode("utf-8")
                    except socket.timeout:
                        pass
            except OSError:
                time.sleep(0.5)

    @classmethod
    def start(cls, args, name):
        log = open(os.path.join(cls.tmp, name + ".log"), "w", encoding="utf-8")
        cls.logs.append(log)
        p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                             env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8"))
        cls.procs.append(p)
        time.sleep(0.8)
        return p

    @classmethod
    def raw(cls, path):
        req = urllib.request.Request(f"http://127.0.0.1:{cls.web}{path}")
        opener = urllib.request.build_opener(_KeinRedirect)
        try:
            r = opener.open(req, timeout=20)
            return r.status, r.headers, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode("utf-8", "replace")

    @classmethod
    def get(cls, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{cls.web}{path}", timeout=30) as r:
            return json.load(r)

    @classmethod
    def post(cls, path, obj, ctype="application/json", origin=None):
        h = {"Content-Type": ctype}
        if origin:
            h["Origin"] = origin
        req = urllib.request.Request(f"http://127.0.0.1:{cls.web}{path}", data=json.dumps(obj).encode(), headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    @classmethod
    def wait(cls, cond, timeout, what):
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                if cond():
                    return
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.5)
        cls.app_log.flush()
        with open(cls.app_log.name, encoding="utf-8") as f:
            tail = "".join(f.readlines()[-20:])
        raise AssertionError(f"Zeitüberschreitung: {what}\n{tail}")

    # ------------------------------------------------------------------
    def test_1_seiten_und_navigation(self):
        st, _h, html = self.raw("/")
        self.assertEqual(st, 200)
        self.assertNotIn('class="bereiche"', html)          # Solar/Wärmepumpe sind Reiter
        for v in ("ov", "ko", "so", "hz", "set"):
            self.assertIn(f'data-v="{v}"', html)
        self.assertIn("/solar/?eingebettet=1&amp;teil=einstellungen", html)
        self.assertIn("/wp/?eingebettet=1&amp;teil=anzeige", html)
        st, h, _ = self.raw("/solar")
        self.assertEqual(st, 301)
        self.assertEqual(h["Location"], "/solar/")
        for pfad, aktiv in (("/solar/", "solar"), ("/wp/", "wp")):
            st, _h, html = self.raw(pfad)
            self.assertEqual(st, 200, pfad)
            self.assertIn(f'data-b="{aktiv}" class="on"', html)
            self.assertNotIn("__BEREICHE__", html)
            self.assertNotIn("__EINBETTEN__", html)
            self.assertIn("classList.add('eb')", html)
        st, h, _ = self.raw("/icon-512.png")
        self.assertEqual(h["Content-Type"], "image/png")
        self.assertEqual(self.raw("/gibtsnicht")[0], 404)

    def test_2_energiefluss_aus_allen_quellen(self):
        self.wait(lambda: self.get("/api/data")["fluss"]["herkunft"]["wp"] == "Shelly innen + außen", 30, "Shellys")
        d = self.get("/api/data")
        f = d["fluss"]
        self.assertEqual(f["herkunft"]["solar"], "Wechselrichter (Modbus)")
        self.assertIn("Huawei", f["herkunft"]["netz"])          # kein Z1 -> berechnet
        self.assertAlmostEqual(f["senken"]["wp_innen"], 3150.0, delta=0.5)
        self.assertAlmostEqual(f["senken"]["wp_aussen"], 1200.5, delta=0.5)
        q = sum(v for z in f["matrix"].values() for v in z.values())
        s = sum(f["senken"].values())
        self.assertAlmostEqual(q, s, delta=3)
        self.assertEqual(d["messstellen"]["wp_innen"]["zustand"], "ok")
        self.assertEqual(d["messstellen"]["z1"]["zustand"], "wartet")
        self.assertEqual(d["tarife"]["haus"]["name"], "Tibber")
        self.assertEqual(d["tarife"]["haus"]["quelle"], "ersatz")        # kein Börsenpreis erreichbar

    def test_3_energie_topics_per_mqtt(self):
        self.wait(lambda: "energie/tarif/wp/name" in self.empfangen and "energie/leistung/waermepumpe_w" in self.empfangen,
                  30, "Energie-Topics")
        self.assertEqual(self.empfangen["energie/tarif/wp/name"], "SimplyGreen")
        self.assertAlmostEqual(float(self.empfangen["energie/verbraucher/wp_innen_w"]), 3150.0, delta=1)
        # Auswahl: abwählen -> nicht mehr gesendet
        st, j = self.post("/api/mqtt/auswahl", {"ausgeschlossen": ["tarif/wp/name"]})
        self.assertTrue(j["ok"], j)
        self.empfangen.pop("energie/tarif/wp/name", None)
        time.sleep(5)
        # abgewählt: höchstens noch die leere Lösch-Nachricht (retained), kein Wert mehr
        self.assertIn(self.empfangen.get("energie/tarif/wp/name"), (None, ""))
        self.assertIn("energie/tarif/haus/name", self.empfangen)
        self.post("/api/mqtt/auswahl", {"ausgeschlossen": []})

    def test_4_tarif_umbenennen(self):
        st, j = self.post("/api/tarife", {"tarife": {"haus": {"name": "Tibber Haus", "art": "fest", "fest_ct": 31.5},
                                                     "wp": {"name": "SimplyGreen WP"}, "einspeisung_ct": 7.94}})
        self.assertTrue(j["ok"], j)
        self.wait(lambda: self.get("/api/data")["tarife"]["haus"]["preis"] == 31.5, 10, "fester Preis")
        d = self.get("/api/data")
        self.assertEqual(d["tarife"]["haus"]["name"], "Tibber Haus")
        self.assertEqual(d["tarife"]["wp"]["name"], "SimplyGreen WP")
        st, j = self.post("/api/tarife", {"tarife": {"haus": {"name": ""}}})
        self.assertFalse(j["ok"])       # leerer Name wird abgelehnt
        self.assertIn("Name", j["fehler"])
        st, j = self.post("/api/tarife", {"tarife": {"haus": {"aufschlag_ct": "abc"}}})
        self.assertFalse(j["ok"])

    def test_5_schutz_vor_fremden_seiten(self):
        st, j = self.post("/api/config", {"web": {"titel": "X"}}, origin="http://evil.example")
        self.assertEqual(st, 403)
        st, j = self.post("/api/messstellen", {}, ctype="text/plain")
        self.assertEqual(st, 403)
        st, j = self.post("/solar/api/steuern", {"aktion": "zwang_start"}, origin="http://evil.example")
        self.assertEqual(st, 403)

    def test_6_topic_suche_und_heizung(self):
        st, j = self.post("/api/topics_suchen", {"sekunden": 3})
        self.assertTrue(j["ok"], j)
        topics = {t["topic"] for t in j["topics"]}
        self.assertIn("t/wp_innen/Power", topics)
        self.wait(lambda: self.get("/api/data")["heizung"], 15, "Heizung")
        h = self.get("/api/data")["heizung"][0]
        self.assertEqual(h["name"], "FBH EG")
        self.assertEqual(h["mittel"], 40.0)

    def test_7_broker_gilt_fuer_alle_bereiche(self):
        c = self.get("/wp/api/config")
        self.assertEqual(c["config"]["mqtt"]["host"], "127.0.0.1")
        self.assertTrue(c["config"]["mqtt"]["client_id"].endswith("-wp"))
        self.assertIn("127.0.0.1", c["broker"])
        s = self.get("/solar/api/config")["config"]
        self.assertTrue(s["mqtt"]["client_id"].endswith("-solar"))
        # Bereich kann Broker nicht ändern
        st, j = self.post("/wp/api/config", {"mqtt": {"host": "1.2.3.4"}, "web": {"port": 1}})
        self.assertTrue(j["ok"], j)
        c = self.get("/wp/api/config")["config"]
        self.assertEqual(c["mqtt"]["host"], "127.0.0.1")
        self.assertEqual(self.get("/api/config")["config"]["web"]["port"], self.web)

    def test_8_import_alter_einstellungen(self):
        alt_solar = {"web": {"port": 8095, "titel": "PV"},
                     "wechselrichter": {"host": "127.0.0.1", "port": self.mb, "intervall_s": 2, "timeout_s": 5,
                                        "verbindungs_pause_s": 0.2},
                     "mqtt": {"aktiv": True, "host": "10.0.0.9", "basis_topic": "huawei_solar"},
                     "steuerung": {"aktiv": True, "pin": "4711", "geraet_sn": "HV2311111111", "geraet_modell": "SUN2000-10K-MAP0",
                                   "einspeisung_erlaubt": True},
                     "smart": {"aktiv": True, "probebetrieb": False, "preis_max_ct": 99},
                     "lastspitze": {"aktiv": True, "probebetrieb": False},
                     "verbraucher": [{"name": "WP", "topic": "t/wp_innen/Power", "json_pfad": "", "faktor": 1}],
                     "config_version": 1}
        st, j = self.post("/api/import", {"art": "solar", "config": alt_solar})
        self.assertTrue(j["ok"], j)
        c = self.get("/solar/api/config")["config"]
        self.assertFalse(c["steuerung"]["aktiv"], "nach dem Import muss die Steuerung gesperrt sein")
        self.assertFalse(c["steuerung"]["einspeisung_erlaubt"])
        self.assertTrue(c["steuerung"]["pin_gesetzt"])
        self.assertEqual(c["steuerung"]["geraet_sn"], "HV2311111111")
        self.assertTrue(c["smart"]["probebetrieb"])
        self.assertTrue(c["lastspitze"]["probebetrieb"])
        self.assertEqual(c["smart"]["preis_max_ct"], 60)          # zur vorsichtigen Seite begrenzt
        self.assertEqual(c["wechselrichter"]["timeout_s"], 15)    # alte Konfiguration < v2
        self.assertEqual(c["mqtt"]["host"], "127.0.0.1")          # Broker war schon eingetragen
        self.assertEqual(len(c["verbraucher"]), 1)
        # zweiter Import ersetzt die PIN -> braucht die aktuelle PIN
        st, j = self.post("/api/import", {"art": "solar", "config": alt_solar, "pin": "0000"})
        self.assertFalse(j["ok"])
        self.assertTrue(j.get("pin_falsch"))
        time.sleep(1)
        st, j = self.post("/api/import", {"art": "solar", "config": alt_solar, "pin": "4711"})
        self.assertTrue(j["ok"], j)
        # falsche Datei
        st, j = self.post("/api/import", {"art": "wp", "config": alt_solar})
        self.assertFalse(j["ok"])
        alt_wp = {"web": {"port": 8084}, "gateway": {"host": "127.0.0.1", "token": "abcdefghijklmnop1234", "token_id": "7",
                                                    "auth_port": self.ka, "daten_port": self.kd, "tls": False},
                  "mqtt": {"aktiv": True, "basis_topic": "bosch_wp"}}
        st, j = self.post("/api/import", {"art": "wp", "config": alt_wp})
        self.assertTrue(j["ok"], j)
        c = self.get("/wp/api/config")["config"]
        self.assertEqual(c["gateway"]["token"], "")              # Token nie an die Webseite
        self.assertEqual(c["gateway"]["token_maske"], "…1234")
        self.assertEqual(c["gateway"]["token_id"], "7")
        # gespeichert in der gemeinsamen config.json
        with open(os.path.join(self.app_dir, "config.json"), encoding="utf-8") as f:
            gesamt = json.load(f)
        self.assertEqual(gesamt["waermepumpe"]["gateway"]["token"], "abcdefghijklmnop1234")
        self.assertEqual(gesamt["solar"]["steuerung"]["pin"], "4711")
        self.assertFalse(gesamt["solar"]["steuerung"]["aktiv"])

    def test_10_keep_alive_bereichswechsel(self):
        """Mehrere Seiten nacheinander über EINE Verbindung (wie der Browser beim Umschalten):
        jede Antwort muss sauber sein – keine Kopfzeilen einer früheren Antwort im Inhalt."""
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.web, timeout=20)
        for pfad in ("/", "/solar/", "/", "/wp/", "/solar/api/data", "/api/data", "/wp/", "/"):
            c.request("GET", pfad)
            r = c.getresponse()
            body = r.read()
            self.assertEqual(r.status, 200, pfad)
            self.assertEqual(len(body), int(r.getheader("Content-Length")), pfad)
            self.assertNotIn(b"HTTP/1.1 200", body[:200], pfad)
            self.assertTrue(body[:1] in (b"<", b"{"), pfad)
        c.close()

    def test_11_monate_je_anbieter(self):
        time.sleep(3)
        m = self.get("/api/monate?n=13")["monate"]
        self.assertTrue(m)
        akt = m[-1]
        self.assertEqual(akt["monat"], time.strftime("%Y-%m"))
        for tid in ("haus", "wp"):
            t = akt["tarife"][tid]
            self.assertIn("name", t)
            self.assertAlmostEqual(t["summe"], round(t["arbeit"] + t["grund"], 2), delta=0.011)
        self.assertGreater(akt["tarife"]["wp"]["kwh"], 0)
        # Verbrauch je Gruppe: ohne Zuordnung landet alles in „ohne Gruppe“, WP innen/außen sind enthalten
        g = akt["gruppen"]
        self.assertIn("ohne Gruppe", g)
        self.assertIn("wp_innen", g["ohne Gruppe"]["senken"])
        self.assertGreater(g["ohne Gruppe"]["kwh"], 0)
        self.assertIn("quellen", g["ohne Gruppe"])
        self.assertAlmostEqual(sum(g["ohne Gruppe"]["quellen"].values()), g["ohne Gruppe"]["kwh"], places=2)
        self.wait(lambda: "energie/monat/bezug_waermepumpe_kwh" in self.empfangen, 20, "Monatswerte per MQTT")

    def test_9_bilanz_und_verlauf(self):
        time.sleep(4)
        b = self.get("/api/bilanz?zeitraum=heute")
        self.assertGreater(b["dauer_s"], 0)
        self.assertTrue(any(k.endswith(">wp_innen") for k in b["e"]))
        self.assertIn("grundpreis", b)
        self.assertIsInstance(self.get("/api/tage?n=5")["tage"], list)
        p = self.get("/api/preise")
        self.assertIn("haus", p["tarife"])
        v = self.get("/api/verlauf?h=1")
        self.assertEqual(v["felder"][0], "t")


class _KeinRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


if __name__ == "__main__":
    unittest.main()
