"""Bereich „Wärmepumpe“ – übernommen aus Bosch-WP-Dashboard-MK1 v1.1.0.

Liest eine Bosch-Wärmepumpe über die lokale REST-API des Connect-Key K 40 RF aus
(nur lesend), zeigt alle Werte auf der Seite /wp/ und sendet jeden Wert als eigenes
MQTT-Topic. Abfrage, Werte, Energie/Arbeitszahlen, Token-Verwaltung und MQTT-Auswahl
sind unverändert aus dem Bosch-WP-Dashboard übernommen.

Neu im Energie-Dashboard: Konfiguration, Protokoll und Webserver stellt das
Hauptprogramm (app.py). Dieser Bereich bekommt eine „Ansicht“ seiner Einstellungen in
der gewohnten Form ({"web", "gateway", "mqtt"}); der MQTT-Broker kommt aus den
gemeinsamen Einstellungen.
"""

import copy
import json
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from wp import katalog
from wp.abfrage import Abfrage
from wp.icons import ICON_180, ICON_512, MANIFEST
from wp.k40 import K40Client, K40Fehler, gateways_suchen, host_bereinigen
from wp.mqtt import MqttPublisher, test_broker
from wp.webui import PAGE

BEREICH = "waermepumpe"
QUELLE = "Bosch-WP-Dashboard-MK1 v1.1.0"

DEFAULT_CONFIG = {
    "web": {"port": 8100, "titel": "Wärmepumpe"},
    "gateway": {"host": "", "token": "", "token_id": "", "client_name": "Bosch-WP-Dashboard",
                "intervall_s": 30, "langsam_s": 120, "signale": True, "aufzeichnungen": True,
                "timeout_s": 10, "auth_port": 9442, "daten_port": 9443, "tls": True},
    "mqtt": {"aktiv": False, "host": "", "port": 1883, "benutzer": "", "passwort": "",
             "client_id": "energie-dashboard-wp", "basis_topic": "bosch_wp", "retain": True,
             "nur_aenderungen": False, "erzwingen_s": 60, "json_topic": False, "signale": True,
             "texte": True, "ausgeschlossen": []},
}
MAX_AUSWAHL = 5000

# Diese MQTT-Einstellungen gehören dem Bereich; Broker/Zugangsdaten kommen aus den
# gemeinsamen Einstellungen des Hauptprogramms.
MQTT_EIGENE = ("basis_topic", "retain", "nur_aenderungen", "erzwingen_s", "json_topic", "signale",
               "texte", "ausgeschlossen")
DEFAULT_ABSCHNITT = {"titel": "Wärmepumpe", "gateway": copy.deepcopy(DEFAULT_CONFIG["gateway"]),
                     "mqtt": dict({"senden": True}, **{k: copy.deepcopy(DEFAULT_CONFIG["mqtt"][k])
                                                     for k in MQTT_EIGENE})}

# Prüfregeln für Einstellungen: (Typ, min, max)
RULES = {
    ("web", "port"): (int, 1, 65535), ("web", "titel"): (str, 0, 60),
    ("gateway", "host"): (str, 0, 255), ("gateway", "token"): (str, 0, 512),
    ("gateway", "token_id"): (str, 0, 64), ("gateway", "client_name"): (str, 1, 64),
    ("gateway", "intervall_s"): (float, 5, 3600), ("gateway", "langsam_s"): (float, 10, 86400),
    ("gateway", "signale"): (bool, 0, 0), ("gateway", "aufzeichnungen"): (bool, 0, 0),
    ("gateway", "timeout_s"): (float, 2, 60), ("gateway", "auth_port"): (int, 1, 65535),
    ("gateway", "daten_port"): (int, 1, 65535), ("gateway", "tls"): (bool, 0, 0),
    ("mqtt", "aktiv"): (bool, 0, 0), ("mqtt", "host"): (str, 0, 255), ("mqtt", "port"): (int, 1, 65535),
    ("mqtt", "benutzer"): (str, 0, 255), ("mqtt", "passwort"): (str, 0, 255),
    ("mqtt", "client_id"): (str, 1, 64), ("mqtt", "basis_topic"): (str, 0, 128),
    ("mqtt", "retain"): (bool, 0, 0), ("mqtt", "nur_aenderungen"): (bool, 0, 0),
    ("mqtt", "erzwingen_s"): (float, 0, 86400), ("mqtt", "json_topic"): (bool, 0, 0),
    ("mqtt", "signale"): (bool, 0, 0), ("mqtt", "texte"): (bool, 0, 0),
}
LABELS = {"web": "Webseite", "gateway": "Gateway", "mqtt": "MQTT"}
FELDNAMEN = {"port": "Port", "titel": "Titel", "host": "Adresse", "client_name": "Client-Name",
             "intervall_s": "Intervall", "langsam_s": "Langsame Werte", "timeout_s": "Timeout",
             "auth_port": "Token-Port", "daten_port": "Daten-Port", "benutzer": "Benutzer", "passwort": "Passwort",
             "client_id": "Client-ID", "basis_topic": "Basis-Topic", "erzwingen_s": "Senden erzwingen nach"}
# Felder, die die Webseite ändern darf (Token nur über eigene Aktionen)
WEB_FELDER = {k for k in RULES if k not in (("gateway", "token"), ("gateway", "token_id"))}

# --------------------------------------------------------------------------
# Verbindung zum Hauptprogramm
# --------------------------------------------------------------------------
HOST = None                 # wird von init() gesetzt (siehe app.py → Host)
APP_VERSION = "?"
DATA_DIR = ""
CONFIG_PATH = ""

LOG = deque(maxlen=400)
_log_lock = threading.Lock()


def log(msg):
    """Protokoll des Bereichs (Seite /wp/) – zusätzlich im Gesamtprotokoll."""
    line = time.strftime("%d.%m.%Y %H:%M:%S") + "  " + msg
    with _log_lock:
        LOG.append(line)
    if HOST is not None:
        HOST.log("Wärmepumpe: " + msg)


# --------------------------------------------------------------------------
# Konfiguration (Ansicht auf den Abschnitt "waermepumpe" der gemeinsamen config.json)
# --------------------------------------------------------------------------
_cfg_lock = threading.Lock()
CONFIG = copy.deepcopy(DEFAULT_CONFIG)


def merge(dst, src):
    if not isinstance(src, dict):
        return
    for k, v in src.items():
        if k in dst and isinstance(dst[k], dict) and isinstance(v, dict):
            merge(dst[k], v)
        elif k in dst:
            dst[k] = v


def ansicht(master):
    """Gemeinsame Konfiguration -> Einstellungen in der Form des Bosch-WP-Dashboards."""
    a = master.get(BEREICH) if isinstance(master.get(BEREICH), dict) else {}
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    cfg["web"]["port"] = master["web"]["port"]
    if isinstance(a.get("titel"), str):
        cfg["web"]["titel"] = a["titel"]
    merge(cfg["gateway"], a.get("gateway") or {})
    am = a.get("mqtt") if isinstance(a.get("mqtt"), dict) else {}
    for k in MQTT_EIGENE:
        if k in am:
            cfg["mqtt"][k] = copy.deepcopy(am[k])
    b = master["mqtt"]
    cfg["mqtt"].update(aktiv=bool(b["aktiv"] and am.get("senden", True) is not False), host=b["host"],
                       port=b["port"], benutzer=b["benutzer"], passwort=b["passwort"],
                       client_id=(b["client_id"] + "-wp")[:64])
    return cfg


def abschnitt(cfg, master):
    """Einstellungen des Bereichs -> Abschnitt der gemeinsamen config.json."""
    alt = master.get(BEREICH) if isinstance(master.get(BEREICH), dict) else {}
    senden = (alt.get("mqtt") or {}).get("senden", True) is not False
    if master["mqtt"]["aktiv"]:            # Schalter auf der Seite = „Werte dieses Bereichs senden“
        senden = bool(cfg["mqtt"]["aktiv"])
    return {"titel": cfg["web"]["titel"], "gateway": copy.deepcopy(cfg["gateway"]),
            "mqtt": dict({"senden": senden}, **{k: copy.deepcopy(cfg["mqtt"][k]) for k in MQTT_EIGENE})}


def load_config():
    global CONFIG
    cfg = ansicht(HOST.master())
    ok, err, cleaned = validate(cfg)
    if not ok:
        log(f"Einstellungen: {err} – betroffene Werte auf Standard gesetzt")
    with _cfg_lock:
        CONFIG = cleaned
    save_config()


def save_config():
    with _cfg_lock:
        data = copy.deepcopy(CONFIG)
    HOST.abschnitt_speichern(BEREICH, lambda master: abschnitt(data, master))


def get_config():
    with _cfg_lock:
        return CONFIG


def set_config(new):
    global CONFIG
    with _cfg_lock:
        CONFIG = new
    save_config()


def master_geaendert():
    """Gemeinsame Einstellungen (Broker, Port) wurden geändert -> Ansicht neu bilden."""
    global CONFIG
    alt = get_config()
    ok, err, cleaned = validate(ansicht(HOST.master()))
    with _cfg_lock:
        CONFIG = cleaned
    if mqtt is not None and cleaned["mqtt"] != alt["mqtt"]:
        mqtt.reload()


def _id_liste_ok(x):
    return (isinstance(x, list) and len(x) <= MAX_AUSWAHL and
            all(isinstance(i, str) and 0 < len(i) <= 300 for i in x))


def validate(cfg):
    """Prüft alle Felder; liefert (ok, fehlertext, bereinigte Konfiguration)."""
    out = copy.deepcopy(cfg)
    errors = []
    for (sec, key), (typ, lo, hi) in RULES.items():
        if not isinstance(out.get(sec), dict):
            out[sec] = copy.deepcopy(DEFAULT_CONFIG[sec])
        val = out.get(sec, {}).get(key)
        default = DEFAULT_CONFIG[sec][key]
        try:
            if typ is bool:
                if not isinstance(val, bool):
                    raise ValueError
            elif typ is int:
                if isinstance(val, bool) or val is None or float(val) != int(float(val)):
                    raise ValueError
                val = int(float(val))
                if not lo <= val <= hi:
                    raise ValueError
            elif typ is float:
                if isinstance(val, bool) or val is None:
                    raise ValueError
                val = float(val)
                if not lo <= val <= hi:
                    raise ValueError
                if val == int(val):
                    val = int(val)
            elif typ is str:
                if not isinstance(val, str):
                    raise ValueError
                val = val.strip()
                if not lo <= len(val) <= hi:
                    raise ValueError
            out[sec][key] = val
        except (ValueError, TypeError):
            bereich = f" (erlaubt {lo}–{hi})" if typ in (int, float) else ""
            errors.append(f"{LABELS[sec]} → {FELDNAMEN.get(key, key)} ungültig{bereich}")
            out[sec][key] = default
    out["gateway"]["host"] = host_bereinigen(out["gateway"]["host"])
    t = out["mqtt"]["basis_topic"].strip("/")
    if any(ch in t for ch in "#+"):
        errors.append("MQTT → Basis-Topic darf kein # oder + enthalten")
        t = DEFAULT_CONFIG["mqtt"]["basis_topic"]
    out["mqtt"]["basis_topic"] = t
    aus = out["mqtt"].get("ausgeschlossen")
    if not _id_liste_ok(aus):
        errors.append("MQTT → Auswahl der gesendeten Werte ungültig")
        aus = []
    out["mqtt"]["ausgeschlossen"] = sorted(set(aus))
    if out["gateway"]["langsam_s"] < out["gateway"]["intervall_s"]:
        out["gateway"]["langsam_s"] = out["gateway"]["intervall_s"]
    return (not errors), "; ".join(errors), out


# --------------------------------------------------------------------------
# Programmteile
# --------------------------------------------------------------------------
abfrage = None
mqtt = None


def mqtt_senden():
    """Wird nach jeder erfolgreichen Abfrage aufgerufen -> jeder Wert als eigenes Topic."""
    if not mqtt:
        return
    c = get_config()["mqtt"]
    if not c["aktiv"]:
        return
    metas, werte = abfrage.mqtt_daten()
    aus = set(c["ausgeschlossen"])
    items = []
    gesamt = {}
    for wid, m in metas:
        if wid in aus:
            continue
        if m.get("familie") == "signal" and not c["signale"]:
            continue
        w = werte.get(wid)
        if not w:
            continue
        v = w["v"]
        if v is not None:
            items.append((m["topic"], v))
            gesamt[m["topic"]] = v
        if c["texte"] and w["t"] is not None and isinstance(v, str) and w["t"] != v:
            items.append((m["topic"] + "_text", w["t"]))
    items.append(("gateway/verbunden", bool(abfrage.status["verbunden"])))
    if c["json_topic"]:
        gesamt["zeit"] = int(time.time())
        items.append(("json", json.dumps(gesamt, ensure_ascii=False, separators=(",", ":"))))
    mqtt.publish_values(items)


AUSWAHL_VERSION = 1   # wird bei jeder Änderung der MQTT-Auswahl/Einstellungen erhöht


def mqtt_auswahl_setzen(ids, senden):
    """Legt fest, ob die Werte (ids) per MQTT gesendet werden. Abgewählte Werte werden
    beim Broker gelöscht (leere retained-Nachricht), damit dort kein alter Wert stehen bleibt."""
    global AUSWAHL_VERSION
    new = copy.deepcopy(get_config())
    aus = set(new["mqtt"]["ausgeschlossen"])
    if senden:
        aus -= set(ids)
    else:
        aus |= set(ids)
    new["mqtt"]["ausgeschlossen"] = sorted(aus)
    ok, err, cleaned = validate(new)
    if not ok:
        return False, err
    set_config(cleaned)
    AUSWAHL_VERSION += 1
    metas, werte = abfrage.mqtt_daten()
    topics = []
    gesucht = set(ids)
    for wid, m in metas:
        if wid in gesucht:
            topics.append(m["topic"])
            w = werte.get(wid) or {}
            if w.get("t") is not None and isinstance(w.get("v"), str):
                topics.append(m["topic"] + "_text")
    c = cleaned["mqtt"]
    if senden:
        mqtt.vergessen(topics)
        threading.Thread(target=mqtt_senden, daemon=True).start()   # sofort senden
    elif c["aktiv"] and c["retain"]:
        mqtt.loeschen(topics)
    return True, ""


def token_maske(tok):
    return ("…" + tok[-4:]) if tok and len(tok) > 8 else ("gesetzt" if tok else "")


# --------------------------------------------------------------------------
# Lebenszyklus (vom Hauptprogramm aufgerufen)
# --------------------------------------------------------------------------
def init(host):
    global HOST, APP_VERSION, DATA_DIR, CONFIG_PATH
    HOST = host
    APP_VERSION = host.version
    DATA_DIR = host.daten_dir("waermepumpe")
    CONFIG_PATH = host.config_path
    load_config()


def start():
    global abfrage, mqtt
    abfrage = Abfrage(get_config, log, DATA_DIR)
    mqtt = MqttPublisher(get_config, log)
    abfrage.listeners.append(mqtt_senden)
    mqtt.start()
    abfrage.start()
    g = get_config()["gateway"]
    if not g["host"] or not g["token"]:
        log("Noch kein Gateway eingerichtet – bitte unter Wärmepumpe → EINSTELLUNGEN eintragen.")


_letzter_status = None


def watchdog():
    """Alle paar Sekunden vom Hauptprogramm aufgerufen."""
    global _letzter_status, abfrage, mqtt
    if abfrage is None:
        return
    if not abfrage.is_alive():
        log("Abfrage-Thread war beendet – wird neu gestartet")
        alt = abfrage
        abfrage = Abfrage(get_config, log, DATA_DIR)
        abfrage.listeners = alt.listeners
        abfrage.start()
    if not mqtt.is_alive():
        log("MQTT-Thread war beendet – wird neu gestartet")
        mqtt = MqttPublisher(get_config, log)
        mqtt.start()
    # Verbindungszustand zum Gateway auch bei Störung per MQTT melden
    jetzt = bool(abfrage.status["verbunden"])
    if jetzt != _letzter_status and mqtt.state["verbunden"] and get_config()["mqtt"]["aktiv"]:
        mqtt.publish_values([("gateway/verbunden", jetzt)])
        _letzter_status = jetzt


def neu_laden():
    """Nach einem Import: Einstellungen neu aus der gemeinsamen Konfiguration lesen."""
    global AUSWAHL_VERSION
    load_config()
    AUSWAHL_VERSION += 1
    if abfrage is not None:
        abfrage.neu_erkennen()
    if mqtt is not None:
        mqtt.reload()


def stop():
    if abfrage is not None:
        abfrage.stop()
        abfrage.energie.speichern()
    if mqtt is not None:
        mqtt.stop()


def status_kurz():
    """Zustand für Kopfzeile/Übersicht des Hauptprogramms."""
    if abfrage is None:
        return {"verbunden": False, "text": "startet"}
    st = abfrage.status
    g = get_config()["gateway"]
    if not g["host"] or not g["token"]:
        return {"verbunden": False, "text": "nicht eingerichtet", "eingerichtet": False}
    return {"verbunden": bool(st["verbunden"]), "text": st.get("zustand") or "", "fehler": st.get("fehler") or "",
            "letzte_abfrage": st.get("letzte_abfrage") or 0, "eingerichtet": True}


# --------------------------------------------------------------------------
# Webserver-Teil (Seite /wp/) – Aufruf über app.py (Handler wird „ausgeliehen“)
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "EnergieDashboard-WP"
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def log_message(self, fmt, *args):  # keine Zugriffsprotokolle in der Konsole
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100_000:
            raise ValueError("Anfrage zu groß")
        raw = self.rfile.read(n) if n else b"{}"
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON-Objekt erwartet")
        return data

    def _gleicher_ursprung(self):
        """Schutz vor Anfragen fremder Webseiten (CSRF): Origin muss zum Host passen."""
        o = self.headers.get("Origin")
        if not o or o == "null":
            return o is None
        return urlparse(o).netloc.lower() == (self.headers.get("Host") or "").lower()

    # ------------------------------------------------------------------
    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        if p in ("/", "/index.html"):
            cfg = get_config()
            title = (cfg["web"]["titel"] or "Wärmepumpe").replace("<", "&lt;").replace(">", "&gt;")
            html = (PAGE.replace("__BEREICHE__", HOST.bereiche_nav("wp"))
                    .replace("__EINBETTEN__", HOST.einbetten())
                    .replace("__DIAGRAMME__", HOST.diagramme_ui("heizung") if hasattr(HOST, "diagramme_ui") else "")
                    .replace("__TITLE__", title).replace("__VERSION__", APP_VERSION))
            return self._send(200, html, "text/html; charset=utf-8")
        if p == "/manifest.json":
            t = get_config()["web"]["titel"] or "Wärmepumpe"
            return self._send(200, MANIFEST.replace("__TITLE__", t.replace('"', "'")),
                              "application/manifest+json; charset=utf-8")
        if p in ("/icon-180.png", "/apple-touch-icon.png", "/apple-touch-icon-precomposed.png"):
            return self._send(200, ICON_180, "image/png", cache=True)
        if p == "/icon-512.png":
            return self._send(200, ICON_512, "image/png", cache=True)
        if p == "/api/data":
            snap = abfrage.snapshot()
            cfg = get_config()
            e = abfrage.energie_daten
            snap.update({
                "version": APP_VERSION, "titel": cfg["web"]["titel"] or "Wärmepumpe",
                "mqtt": dict(mqtt.state, aktiv=cfg["mqtt"]["aktiv"]),
                "basis_topic": cfg["mqtt"]["basis_topic"],
                "auswahl_version": AUSWAHL_VERSION,
                "gateway": {"host": cfg["gateway"]["host"], "token": bool(cfg["gateway"]["token"])},
                "energie": {"summen": e.get("summen"), "quelle": e.get("quelle")},
                "broker": HOST.broker_text(),
                "rohre": HOST.rohr_temperaturen() if hasattr(HOST, "rohr_temperaturen") else {},
                "zeit": time.time()})
            return self._send(200, snap)
        if p == "/api/meta":
            liste, mv = abfrage.meta_liste()
            c = get_config()["mqtt"]
            return self._send(200, {"werte": liste, "meta_version": mv, "gruppen": katalog.GRUPPEN,
                                    "mqtt_aus": c["ausgeschlossen"], "mqtt_signale": c["signale"],
                                    "auswahl_version": AUSWAHL_VERSION})
        if p == "/api/verlauf":
            try:
                h = float(parse_qs(u.query).get("h", ["24"])[0])
            except ValueError:
                h = 24
            h = max(0.5, min(48, h))
            return self._send(200, {"felder": abfrage.verlauf.FELDER, "punkte": abfrage.verlauf.get(h)})
        if p == "/api/energie":
            return self._send(200, abfrage.energie_daten)
        if p == "/api/config":
            cfg = copy.deepcopy(get_config())
            cfg["mqtt"]["passwort_gesetzt"] = bool(cfg["mqtt"]["passwort"])
            cfg["mqtt"]["passwort"] = ""
            cfg["gateway"]["token_maske"] = token_maske(cfg["gateway"]["token"])
            cfg["gateway"]["token"] = ""
            return self._send(200, {"config": cfg, "datei": CONFIG_PATH, "broker": HOST.broker_text()})
        if p == "/api/log":
            with _log_lock:
                lines = list(LOG)
            return self._send(200, {"zeilen": lines})
        if p == "/api/tokens":
            g = get_config()["gateway"]
            if not g["host"] or not g["token"]:
                return self._send(200, {"ok": False, "fehler": "Kein Gateway oder kein Token eingestellt"})
            try:
                cl = K40Client(g["host"], g["token"], g["auth_port"], g["daten_port"], g["tls"], g["timeout_s"])
                return self._send(200, {"ok": True, "tokens": cl.tokens_auflisten(), "eigene_id": g["token_id"]})
            except K40Fehler as e:
                return self._send(200, {"ok": False, "fehler": str(e)})
        return self._send(404, {"fehler": "nicht gefunden"})

    def do_POST(self):
        p = urlparse(self.path).path
        if not self._gleicher_ursprung():
            return self._send(403, {"ok": False, "fehler": "Anfrage von fremder Seite abgelehnt"})
        try:
            data = self._json_body()
        except (ValueError, UnicodeDecodeError) as e:
            return self._send(400, {"ok": False, "fehler": f"Ungültige Anfrage: {e}"})
        if p == "/api/config":
            return self._save_config(data)
        if p == "/api/token_anfordern":
            return self._token_anfordern(data)
        if p == "/api/token_manuell":
            tok = str(data.get("token") or "").strip()
            if not tok or len(tok) > 512 or any(c.isspace() for c in tok):
                return self._send(200, {"ok": False, "fehler": "Token ungültig"})
            new = copy.deepcopy(get_config())
            new["gateway"]["token"] = tok
            new["gateway"]["token_id"] = ""
            set_config(new)
            log("Token manuell eingetragen")
            abfrage.reload()
            return self._send(200, {"ok": True, "maske": token_maske(tok)})
        if p == "/api/token_widerrufen":
            return self._token_widerrufen(data)
        if p == "/api/test_gateway":
            return self._test_gateway(data)
        if p == "/api/suchen":
            res = gateways_suchen(3.0)
            return self._send(200, {"ok": True, "gefunden": res})
        if p == "/api/mqtt_auswahl":
            ids, senden = data.get("ids"), data.get("senden")
            if not _id_liste_ok(ids) or not ids or not isinstance(senden, bool):
                return self._send(200, {"ok": False, "fehler": "Ungültige Auswahl"})
            ok, err = mqtt_auswahl_setzen(list(dict.fromkeys(ids)), senden)
            if not ok:
                return self._send(200, {"ok": False, "fehler": err})
            n = len(ids)
            if n == 1:
                log(f"MQTT-Auswahl: 1 Wert wird {'gesendet' if senden else 'nicht mehr gesendet'}")
            else:
                log(f"MQTT-Auswahl: {n} Werte werden {'gesendet' if senden else 'nicht mehr gesendet'}")
            return self._send(200, {"ok": True, "auswahl_version": AUSWAHL_VERSION,
                                    "ausgeschlossen": len(get_config()["mqtt"]["ausgeschlossen"])})
        if p == "/api/erkennen":
            abfrage.neu_erkennen()
            log("Neue Erkennung angefordert")
            return self._send(200, {"ok": True})
        if p == "/api/aufzeichnungen":
            abfrage.aufzeichnungen_neu()
            return self._send(200, {"ok": True})
        if p == "/api/test_mqtt":
            cur = get_config()["mqtt"]
            pw = data.get("passwort") if data.get("passwort") else cur["passwort"]
            try:
                port = int(data.get("port") or 1883)
            except (TypeError, ValueError):
                port = 1883
            host = str(data.get("host") or "").strip()
            if not host:
                return self._send(200, {"ok": False, "fehler": "kein Broker angegeben"})
            return self._send(200, test_broker(host, port, str(data.get("benutzer") or ""), pw,
                                               str(data.get("client_id") or "energie-wp")))
        return self._send(404, {"ok": False, "fehler": "nicht gefunden"})

    # ------------------------------------------------------------------
    def _token_anfordern(self, data):
        cur = get_config()["gateway"]
        host = host_bereinigen(str(data.get("host") or cur["host"]))
        login = str(data.get("login") or "").strip()
        pw = str(data.get("passwort") or "")
        name = str(data.get("client_name") or cur["client_name"] or "Bosch-WP-Dashboard").strip()[:64]
        if not host:
            return self._send(200, {"ok": False, "fehler": "Bitte zuerst die Adresse des Gateways eintragen"})
        if not login or not pw:
            return self._send(200, {"ok": False, "fehler": "Login und Passwort vom Typenschild eintragen"})
        cl = K40Client(host, "", cur["auth_port"], cur["daten_port"], cur["tls"], cur["timeout_s"])
        try:
            j = cl.token_anfordern(login, pw, name)
        except K40Fehler as e:
            log(f"Token-Anforderung fehlgeschlagen: {e}")
            return self._send(200, {"ok": False, "fehler": str(e), "status": e.status})
        tok = str(j["access_token"])
        cl.token = tok
        tid = ""
        try:
            liste = cl.tokens_auflisten()
            passend = [t for t in liste if t["client_name"] == name]
            if passend:
                tid = max(passend, key=lambda t: (t["erstellt"], t["token_id"]))["token_id"]
        except K40Fehler:
            pass
        new = copy.deepcopy(get_config())
        new["gateway"].update(host=host, token=tok, token_id=tid, client_name=name)
        set_config(new)
        log(f"Neues Zugangstoken für {host} erhalten (Client-Name „{name}“)")
        abfrage.neu_erkennen()
        return self._send(200, {"ok": True, "maske": token_maske(tok), "token_id": tid,
                                "scope": j.get("scope", "")})

    def _token_widerrufen(self, data):
        g = get_config()["gateway"]
        tid = str(data.get("token_id") or "").strip()
        if not tid:
            return self._send(200, {"ok": False, "fehler": "keine Token-ID"})
        cl = K40Client(g["host"], g["token"], g["auth_port"], g["daten_port"], g["tls"], g["timeout_s"])
        try:
            cl.token_widerrufen(tid, str(data.get("usage_type") or "private"))
        except K40Fehler as e:
            return self._send(200, {"ok": False, "fehler": str(e)})
        log(f"Token {tid} auf dem Gateway widerrufen")
        if tid == g["token_id"]:
            new = copy.deepcopy(get_config())
            new["gateway"]["token"] = ""
            new["gateway"]["token_id"] = ""
            set_config(new)
            abfrage.reload()
            return self._send(200, {"ok": True, "eigenes": True})
        return self._send(200, {"ok": True})

    def _test_gateway(self, data):
        g = get_config()["gateway"]
        host = host_bereinigen(str(data.get("host") or g["host"]))
        if not host:
            return self._send(200, {"ok": False, "fehler": "keine Adresse"})
        tok = g["token"] if host == g["host"] else ""
        cl = K40Client(host, tok, g["auth_port"], g["daten_port"], g["tls"], min(g["timeout_s"], 8))
        erg = {"host": host}
        try:
            if tok:
                st, j = cl.get("/gateway/brand")
                if st == 200:
                    erg["marke"] = (j or {}).get("value", "")
                    st2, j2 = cl.get("/gateway/versionFirmware")
                    erg["firmware"] = (j2 or {}).get("value", "") if st2 == 200 else ""
                    return self._send(200, dict(erg, ok=True, text=f"OK – {erg['marke']} Gateway, Firmware {erg['firmware'] or '?'}"))
                if st in (401, 403):
                    return self._send(200, dict(erg, ok=False, fehler="Gateway erreichbar, aber das Token wird abgelehnt – neues Token anfordern"))
                return self._send(200, dict(erg, ok=False, fehler=f"Gateway antwortet mit HTTP {st} – Firmware 15.00.01 oder neuer nötig"))
            # ohne Token: nur Erreichbarkeit der beiden Ports prüfen
            st, _ = cl.get("/gateway/brand")
            if st in (401, 403):
                return self._send(200, dict(erg, ok=True, text=f"Gateway erreichbar (Port {g['daten_port']}). Jetzt ein Token anfordern."))
            return self._send(200, dict(erg, ok=True, text=f"Gateway erreichbar (HTTP {st}). Jetzt ein Token anfordern."))
        except K40Fehler as e:
            return self._send(200, dict(erg, ok=False, fehler=str(e) + " – stimmt die Adresse? Firmware ab 15.00.01?"))
        finally:
            cl.close()

    def _save_config(self, data):
        global AUSWAHL_VERSION
        new = copy.deepcopy(get_config())
        for sec in ("web", "gateway", "mqtt"):
            if isinstance(data.get(sec), dict):
                for k, v in data[sec].items():
                    if (sec, k) in WEB_FELDER:
                        new[sec][k] = v
        old = get_config()
        # Port und Broker legt das Hauptprogramm fest (Energie → Einstellungen)
        new["web"]["port"] = old["web"]["port"]
        for k in ("host", "port", "benutzer", "passwort", "client_id"):
            new["mqtt"][k] = old["mqtt"][k]
        ok, err, cleaned = validate(new)
        if not ok:
            return self._send(200, {"ok": False, "fehler": err})
        if cleaned["gateway"]["host"] != old["gateway"]["host"] and old["gateway"]["token"]:
            # anderes Gateway -> altes Token passt nicht mehr
            cleaned["gateway"]["token"] = ""
            cleaned["gateway"]["token_id"] = ""
            log("Gateway-Adresse geändert – bitte für das neue Gateway ein Token anfordern")
        set_config(cleaned)
        # Ansicht neu bilden (MQTT „aktiv“ hängt auch vom gemeinsamen Broker-Schalter ab)
        master_geaendert()
        cleaned = get_config()
        AUSWAHL_VERSION += 1
        log("Einstellungen gespeichert")
        if cleaned["gateway"] != old["gateway"]:
            if cleaned["gateway"]["signale"] != old["gateway"]["signale"]:
                abfrage.neu_erkennen()
            else:
                abfrage.reload()
        if cleaned["mqtt"] != old["mqtt"]:
            mqtt.reload()
        return self._send(200, {"ok": True})
