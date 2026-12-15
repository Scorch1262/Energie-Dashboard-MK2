"""Energie-Dienst: sammelt alle Werte, berechnet den Energiefluss, bucht Energie und Kosten
und sendet die Ergebnisse per MQTT. Läuft als eigener Thread (Takt 2 s) und stirbt nie."""

import json
import os
import threading
import time

from energie import diagramme, fluss, messstellen, reiter, tarife
from energie.bilanz import Bilanz, Verlauf, summieren, tag_key
from energie.messstellen import Messwerte
from solar.mqtt import MqttPublisher

TAKT_S = 2.0
MAX_DT_S = 30.0          # größere Lücken (Programm hing, Rechner schlief) werden nicht gebucht
SPEICHERN_S = 300
WP_SENKEN = ("wp_innen", "wp_aussen", "wp")
UNTER = messstellen.UNTER


class EnergieDienst(threading.Thread):
    def __init__(self, cfg_getter, master_getter, log, daten_dir, quellen):
        """cfg_getter() -> Abschnitt "energie"; master_getter() -> gemeinsame Konfiguration;
        quellen: Objekt mit solar(), wp(), spot(ts), spot_slots()."""
        super().__init__(daemon=True, name="Energie")
        self.cfg_getter = cfg_getter
        self.master_getter = master_getter
        self.log = log
        self.quellen = quellen
        self.messwerte = Messwerte(cfg_getter)
        self.messwerte.diagramme = diagramme.DiagrammSpeicher(os.path.join(daten_dir, "diagramme.json"), cfg_getter)
        self.messwerte.reiter = reiter.ReiterSpeicher(os.path.join(daten_dir, "reiter_diagramme.json"),
                                                      lambda: cfg_getter().get("reiter"))
        self.bilanz = Bilanz(os.path.join(daten_dir, "tage.json"))
        self.verlauf = Verlauf(os.path.join(daten_dir, "verlauf.json"))
        self.mqtt = MqttPublisher(self._mqtt_cfg, lambda m: log("Energie: " + m), subscriptions=self.messwerte.topics,
                                  on_message=self.messwerte.on_message)
        self.lock = threading.Lock()
        self.letzt = None             # letzte Berechnung (für die Webseite)
        self.beat = time.time()
        self.fehler = ""
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._letzter_takt = None
        self._letztes_speichern = time.time()
        self._letztes_mqtt = 0.0
        self.mqtt_letzte = []         # zuletzt gebildete MQTT-Werte (für die Auswahl-Tabelle)

    # ------------------------------------------------------------------ MQTT
    def _mqtt_cfg(self):
        m = self.master_getter()
        e = self.cfg_getter()["mqtt"]
        b = m["mqtt"]
        return {"mqtt": {"aktiv": bool(b["aktiv"]), "host": b["host"], "port": b["port"],
                         "benutzer": b["benutzer"], "passwort": b["passwort"], "client_id": b["client_id"][:64],
                         "basis_topic": e["basis_topic"], "retain": e["retain"],
                         "nur_aenderungen": e["nur_aenderungen"], "erzwingen_s": e["erzwingen_s"],
                         "ausgeschlossen": e["ausgeschlossen"]}}

    # ------------------------------------------------------------------ Steuerung
    def start(self):
        self.mqtt.start()
        super().start()

    def stop(self):
        self._stop.set()
        self._wake.set()
        self.speichern(erzwingen=True)
        self.mqtt.stop()

    def poke(self):
        self._wake.set()

    def speichern(self, erzwingen=False):
        self.bilanz.speichern()
        self.verlauf.speichern()
        self.messwerte.diagramme.speichern()
        self.messwerte.reiter.speichern()

    # ------------------------------------------------------------------ Eingänge
    def eingaenge(self, jetzt=None):
        jetzt = jetzt or time.time()
        c = self.cfg_getter()
        alter = float(c["max_alter_s"])
        e = {}
        info = {"solar": None, "wp": None}
        s = self.quellen.solar()
        soc = None
        if s:
            vals, _static, st, intervall = s
            frisch = st.get("verbunden") and jetzt - (st.get("letzte_abfrage") or 0) <= max(3 * intervall, 60)
            info["solar"] = bool(frisch)
            if frisch:
                e["pv"] = vals.get("pv_leistung")
                e["akku"] = vals.get("akku_leistung") if vals.get("_akku") else 0.0
                e["wr"] = vals.get("wr_leistung")
                e["huawei_netz"] = vals.get("netz_leistung") if vals.get("_zaehler") else None
                soc = vals.get("akku_soc") if vals.get("_akku") else None
        w = self.quellen.wp()
        if w:
            frisch = w.get("verbunden") and jetzt - (w.get("letzte_abfrage") or 0) <= max(3 * w.get("intervall", 30), 120)
            info["wp"] = bool(frisch)
            if frisch:
                e["wp_gateway"] = w.get("el_leistung")
        ms = c["messstellen"]
        mw = self.messwerte
        for mid in ("wp_innen", "wp_aussen"):
            if ms[mid]["aktiv"] and ms[mid]["topic"]:
                e[mid] = mw.wert(mid, alter)
        if ms["solar"]["aktiv"] and ms["solar"]["topic"]:
            e["solar_shelly"] = mw.wert("solar", alter)
        for zid in ("z1", "z2"):
            z = ms[zid]
            if not z["aktiv"] or not z["topic"] or z["rolle"] == "aus":
                continue
            v = mw.wert(zid, alter)
            if z["rolle"] == "netz":
                e["netz_z1"] = v
            elif z["rolle"] == "wp":
                e["wp_z2"] = v
            elif z["rolle"] == "haus":
                e["haus_z"] = v
        e["unter"] = [{"id": u, "name": ms[u]["name"], "zweig": messstellen.effektiver_zweig(ms, u),
                       "in": messstellen.eltern(ms, u),
                       "w": mw.wert(u, alter) if ms[u]["topic"] else None}
                      for u in UNTER if ms[u]["aktiv"]]
        return e, soc, info

    def zweig_von(self, senke):
        if senke in WP_SENKEN:
            return "wp"
        ms = self.cfg_getter()["messstellen"]
        if senke in UNTER and messstellen.effektiver_zweig(ms, senke) == "wp":
            return "wp"
        return "haus"

    def preise(self, ts):
        c = self.cfg_getter()["tarife"]
        out, quelle = {}, {}
        for tid in tarife.TARIF_IDS:
            out[tid], quelle[tid] = tarife.preis(c[tid], ts, self.quellen.spot,
                                                 lambda tid=tid: self.messwerte.wert("preis:" + tid, 3 * 3600))
        return out, quelle

    # ------------------------------------------------------------------ Hauptschleife
    def run(self):
        while not self._stop.is_set():
            try:
                self.takt()
                self.fehler = ""
            except Exception as e:  # noqa: BLE001 – der Thread darf nie sterben
                msg = f"{type(e).__name__}: {e}"
                if msg != self.fehler:
                    self.log(f"Energie: unerwarteter Fehler: {msg}")
                self.fehler = msg
            self.beat = time.time()
            self._wake.wait(TAKT_S)
            self._wake.clear()

    def takt(self, jetzt=None):
        jetzt = jetzt or time.time()
        c = self.cfg_getter()
        e, soc, info = self.eingaenge(jetzt)
        e["netz_quelle"] = c.get("netz_quelle", "huawei")
        r = fluss.berechnen(e)
        preise, pquelle = self.preise(jetzt)
        r["soc"] = soc
        r["preise"] = preise
        r["preis_quelle"] = pquelle
        r["quellen_ok"] = info
        r["zeit"] = jetzt
        # Energie und Kosten buchen
        if self._letzter_takt is not None:
            dt = jetzt - self._letzter_takt
            if 0 < dt <= MAX_DT_S:
                self.bilanz.buchen(jetzt, dt, r["matrix"], preise, float(c["tarife"]["einspeisung_ct"]), self.zweig_von)
        self._letzter_takt = jetzt
        for zid in ("z1", "z2"):
            z = c["messstellen"][zid]
            if z["aktiv"] and (z["bezug_topic"] or z["einsp_topic"]):
                b = self.messwerte.wert(zid + ":bezug", 6 * 3600) if z["bezug_topic"] else None
                ein = self.messwerte.wert(zid + ":einsp", 6 * 3600) if z["einsp_topic"] else None
                if b is not None or ein is not None:
                    self.bilanz.zaehlerstand(jetzt, zid, b, ein)
        wv = r["werte"]
        self.verlauf.add(jetzt, [wv["pv"], wv["haus"], wv["waermepumpe"], wv["akku"], wv["netz"], soc,
                                 preise["haus"], preise["wp"]])
        with self.lock:
            self.letzt = r
        if jetzt - self._letztes_speichern >= SPEICHERN_S:
            self._letztes_speichern = jetzt
            self.speichern()
        if jetzt - self._letztes_mqtt >= float(c["mqtt"]["intervall_s"]):
            self._letztes_mqtt = jetzt
            self.mqtt_senden(r)
        return r

    # ------------------------------------------------------------------ Ausgabe
    def aktuell(self):
        with self.lock:
            return self.letzt

    def heute(self):
        return self.bilanz.tag(tag_key(time.time()))

    def mqtt_werte(self, r):
        c = self.cfg_getter()
        t = c["tarife"]
        wv = r["werte"]
        items = [("leistung/pv_w", wv["pv"]), ("leistung/akku_w", wv["akku"]), ("leistung/netz_w", wv["netz"]),
                 ("leistung/bezug_w", wv["bezug"]), ("leistung/einspeisung_w", wv["einspeisung"]),
                 ("leistung/haushalt_gesamt_w", wv["haus"]), ("leistung/waermepumpe_w", wv["waermepumpe"]),
                 ("leistung/wp_zaehler_w", wv["wp"]),
                 ("leistung/verbrauch_w", wv["verbrauch"]),
                 ("leistung/netz_haushalt_w", r["quellen"]["netz_haus"]),
                 ("leistung/netz_waermepumpe_w", r["quellen"]["netz_wp"])]
        for s, w in r["senken"].items():
            if s in ("akku", "einspeisung", "differenz"):
                continue
            items.append((f"verbraucher/{s}_w", w))
        items += [("akku/soc_pct", r.get("soc")), ("quote/autarkie_pct", wv["autarkie_pct"]),
                  ("quote/eigenverbrauch_pct", wv["eigenverbrauch_pct"])]
        # Herkunft je Bereich (Haushalt gesamt, Wärmepumpe)
        m = r["matrix"]
        for bereich, senken in (("haushalt", [s for s in r["senken"] if self.zweig_von(s) == "haus"
                                              and s not in ("akku", "einspeisung", "verluste", "differenz")]),
                                ("waermepumpe", [s for s in r["senken"] if s in WP_SENKEN]),
                                ("wp_zaehler", [s for s in r["senken"] if self.zweig_von(s) == "wp"])):
            werte = {}
            for q, z in m.items():
                werte[q] = sum(z.get(s, 0.0) for s in senken)
            summe = sum(werte.values())
            for q, name in (("pv", "pv"), ("akku", "akku")):
                items.append((f"herkunft/{bereich}/{name}_pct", round(100 * werte.get(q, 0) / summe, 1) if summe > 0 else None))
            netz = werte.get("netz_haus", 0) + werte.get("netz_wp", 0)
            items.append((f"herkunft/{bereich}/netz_pct", round(100 * netz / summe, 1) if summe > 0 else None))
        for tid in tarife.TARIF_IDS:
            items += [(f"tarif/{tid}/name", t[tid]["name"]), (f"tarif/{tid}/preis_ct", r["preise"][tid])]
        h = self.heute() or {}
        if h:
            e = h.get("e", {})
            pv = sum(v for k, v in e.items() if k.startswith("pv>"))
            items += [("heute/pv_kwh", round(pv / 1000, 3)),
                      ("heute/bezug_haushalt_kwh", round(h["netz"]["haus"] / 1000, 3)),
                      ("heute/bezug_waermepumpe_kwh", round(h["netz"]["wp"] / 1000, 3)),
                      ("heute/einspeisung_kwh", round(h["einsp_wh"] / 1000, 3)),
                      ("heute/kosten_haushalt_eur", round(h["kosten"]["haus"], 3)),
                      ("heute/kosten_waermepumpe_eur", round(h["kosten"]["wp"], 3)),
                      ("heute/erloes_einspeisung_eur", round(h["erloes"], 3))]
            verbr = {}
            for k, v in e.items():
                z = k.split(">", 1)[1]
                if z not in ("akku", "einspeisung", "verluste", "differenz"):
                    verbr[z] = verbr.get(z, 0.0) + v
            for z, v in verbr.items():
                items.append((f"heute/verbrauch_{z}_kwh", round(v / 1000, 3)))
        mo = self.monat_summe()
        tf = c["tarife"]
        for tid, name in (("haus", "haushalt"), ("wp", "waermepumpe")):
            grund = tarife.grundpreis_tage(tf[tid], mo.get("tag_keys") or []) if mo.get("tag_keys") \
                else tarife.grundpreis_tag(tf[tid]) * mo["tage"]
            items += [(f"monat/bezug_{name}_kwh", round(mo["netz"][tid] / 1000, 3)),
                      (f"monat/kosten_{name}_eur", round(mo["kosten"][tid] + grund, 2))]
        return items

    def mqtt_senden(self, r):
        items = self.mqtt_werte(r)
        c = self.cfg_getter()["mqtt"]
        self.mqtt_letzte = [(k, v) for k, v in items]
        if not self.master_getter()["mqtt"]["aktiv"] or not c["senden"]:
            return
        aus = set(c["ausgeschlossen"])
        items = [(k, v) for k, v in items if k not in aus]
        if c["json_topic"] and "json" not in aus:
            items.append(("json", json.dumps({k: v for k, v in items}, ensure_ascii=False, separators=(",", ":"))))
        self.mqtt.publish_values(items)

    def monat_summe(self):
        """Laufender Monat (nur Summen, ohne alle Tage zu kopieren)."""
        pre = time.strftime("%Y-%m")
        out = {"netz": {"haus": 0.0, "wp": 0.0}, "kosten": {"haus": 0.0, "wp": 0.0}, "tage": 0, "tag_keys": []}
        with self.bilanz.lock:
            for k, t in self.bilanz.tage.items():
                if k.startswith(pre):
                    out["tage"] += 1
                    out["tag_keys"].append(k)
                    for tid in ("haus", "wp"):
                        out["netz"][tid] += t["netz"][tid]
                        out["kosten"][tid] += t["kosten"][tid]
        return out

    # ------------------------------------------------------------------ Auswertungen für die Webseite
    def zeitraum(self, art):
        """Bilanz eines Zeitraums: heute, gestern, monat, vormonat, jahr."""
        jetzt = time.time()
        lt = time.localtime(jetzt)
        alle = self.bilanz.tage_liste(800)
        if art == "heute":
            keys = {tag_key(jetzt)}
        elif art == "gestern":
            keys = {tag_key(jetzt - 86400)}
        elif art == "monat":
            pre = time.strftime("%Y-%m", lt)
            keys = {k for k, _t in alle if k.startswith(pre)}
        elif art == "vormonat":
            j, m = (lt.tm_year, lt.tm_mon - 1) if lt.tm_mon > 1 else (lt.tm_year - 1, 12)
            pre = f"{j:04d}-{m:02d}"
            keys = {k for k, _t in alle if k.startswith(pre)}
        elif art == "jahr":
            pre = time.strftime("%Y", lt)
            keys = {k for k, _t in alle if k.startswith(pre)}
        else:
            keys = set()
        out = summieren([t for k, t in alle if k in keys])
        out["tag_keys"] = sorted(k for k, t in alle if k in keys and t)
        return out
