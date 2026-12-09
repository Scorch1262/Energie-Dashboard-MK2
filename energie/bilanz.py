"""Tagesbilanzen und Verlauf.

Je Tag werden die Energiemengen jeder Verbindung Quelle -> Verbraucher (Wh), die Netzkosten
je Verbraucher (nach dem Tarif des jeweiligen Zweigs und dem Preis im Augenblick des Bezugs),
die vermiedenen Kosten durch PV/Akku und der Erlös der Einspeisung aufsummiert. Dazu kommen
die Zählerstände der Zähler Z1/Z2 am Tagesanfang und zuletzt (Vergleich mit der Rechnung).
"""

import json
import os
import threading
import time

TAGE_MAX = 800
VERLAUF_RASTER_S = 60
VERLAUF_STUNDEN = 72
# Spalten des Verlaufs
VERLAUF_FELDER = ["t", "pv", "haushalt", "wp", "akku", "netz", "soc", "preis_haus", "preis_wp"]


def tag_key(ts):
    return time.strftime("%Y-%m-%d", time.localtime(ts))


def _atomar_schreiben(pfad, daten):
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, pfad)


class Bilanz:
    def __init__(self, pfad):
        self.pfad = pfad
        self.lock = threading.Lock()
        self.tage = {}
        self._geaendert = False
        self.laden()

    def laden(self):
        try:
            with open(self.pfad, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and isinstance(d.get("tage"), dict):
                self.tage = {k: v for k, v in d["tage"].items() if isinstance(v, dict)}
        except (OSError, ValueError):
            self.tage = {}

    def speichern(self):
        with self.lock:
            if not self._geaendert:
                return
            daten = {"version": 1, "tage": dict(sorted(self.tage.items())[-TAGE_MAX:])}
            self._geaendert = False
        try:
            _atomar_schreiben(self.pfad, daten)
        except OSError:
            pass

    def _tag(self, key):
        t = self.tages_obj(key)
        return t

    def tages_obj(self, key):
        t = self.tage.get(key)
        if t is None:
            t = self.tage[key] = {"e": {}, "k": {}, "v": {}, "netz": {"haus": 0.0, "wp": 0.0},
                                  "kosten": {"haus": 0.0, "wp": 0.0}, "einsp_wh": 0.0, "erloes": 0.0,
                                  "dauer_s": 0.0, "preis_sum": {"haus": 0.0, "wp": 0.0}, "z": {}}
        return t

    def buchen(self, ts, dt, matrix, preise, verguetung_ct, zweig_von):
        """matrix: {quelle: {senke: W}}, preise: {"haus": ct, "wp": ct}, zweig_von(senke) -> "haus"|"wp"."""
        if dt <= 0:
            return
        h = dt / 3600.0
        with self.lock:
            t = self._tag(tag_key(ts))
            e, k, v = t["e"], t["k"], t["v"]
            for q, ziele in matrix.items():
                for z, w in ziele.items():
                    if w <= 0:
                        continue
                    wh = w * h
                    key = f"{q}>{z}"
                    e[key] = e.get(key, 0.0) + wh
                    if q == "netz_haus":
                        eur = wh / 1000.0 * preise["haus"] / 100.0
                        k[z] = k.get(z, 0.0) + eur
                        t["netz"]["haus"] += wh
                        t["kosten"]["haus"] += eur
                    elif q == "netz_wp":
                        eur = wh / 1000.0 * preise["wp"] / 100.0
                        k[z] = k.get(z, 0.0) + eur
                        t["netz"]["wp"] += wh
                        t["kosten"]["wp"] += eur
                    elif q in ("pv", "akku") and z not in ("einspeisung", "akku", "verluste", "differenz"):
                        # vermiedene Kosten: was der Strom aus dem Netz gekostet hätte
                        v[z] = v.get(z, 0.0) + wh / 1000.0 * preise[zweig_von(z)] / 100.0
                    if z == "einspeisung":
                        t["einsp_wh"] += wh
                        t["erloes"] += wh / 1000.0 * verguetung_ct / 100.0
            t["dauer_s"] += dt
            t["preis_sum"]["haus"] += preise["haus"] * dt
            t["preis_sum"]["wp"] += preise["wp"] * dt
            self._geaendert = True

    def zaehlerstand(self, ts, zid, bezug, einsp):
        """Zählerstände (kWh) merken: erster Wert des Tages und letzter Wert."""
        with self.lock:
            t = self._tag(tag_key(ts))
            z = t["z"].setdefault(zid, {})
            if bezug is not None:
                z.setdefault("b0", bezug)
                z["b"] = bezug
            if einsp is not None:
                z.setdefault("e0", einsp)
                z["e"] = einsp
            self._geaendert = True

    def tag(self, key):
        with self.lock:
            t = self.tage.get(key)
            return json.loads(json.dumps(t)) if t else None

    def tage_liste(self, anzahl=400):
        with self.lock:
            keys = sorted(self.tage)[-anzahl:]
            return [(k, json.loads(json.dumps(self.tage[k]))) for k in keys]


def summieren(tage):
    """Mehrere Tagesobjekte zusammenfassen (z. B. Monat)."""
    out = {"e": {}, "k": {}, "v": {}, "netz": {"haus": 0.0, "wp": 0.0}, "kosten": {"haus": 0.0, "wp": 0.0},
           "einsp_wh": 0.0, "erloes": 0.0, "dauer_s": 0.0, "preis_sum": {"haus": 0.0, "wp": 0.0}, "tage": 0, "z": {}}
    for t in tage:
        if not t:
            continue
        out["tage"] += 1
        for f in ("e", "k", "v"):
            for k, val in t.get(f, {}).items():
                out[f][k] = out[f].get(k, 0.0) + val
        for f in ("netz", "kosten", "preis_sum"):
            for k in ("haus", "wp"):
                out[f][k] += (t.get(f) or {}).get(k, 0.0)
        out["einsp_wh"] += t.get("einsp_wh", 0.0)
        out["erloes"] += t.get("erloes", 0.0)
        out["dauer_s"] += t.get("dauer_s", 0.0)
        for zid, z in (t.get("z") or {}).items():
            o = out["z"].setdefault(zid, {"bezug": 0.0, "einsp": 0.0})
            if "b0" in z and "b" in z:
                o["bezug"] += max(0.0, z["b"] - z["b0"])
            if "e0" in z and "e" in z:
                o["einsp"] += max(0.0, z["e"] - z["e0"])
    return out


class Verlauf:
    """Verlauf der letzten 72 Stunden, ein Punkt je Minute (Mittelwerte)."""

    def __init__(self, pfad):
        self.pfad = pfad
        self.lock = threading.Lock()
        self.punkte = []
        self._summe = None
        self._n = 0
        self._slot = None
        try:
            with open(pfad, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, list):
                grenze = time.time() - VERLAUF_STUNDEN * 3600
                self.punkte = [p for p in d if isinstance(p, list) and len(p) == len(VERLAUF_FELDER) and p[0] >= grenze]
        except (OSError, ValueError):
            pass

    def add(self, ts, werte):
        """werte: Liste wie VERLAUF_FELDER[1:] (None erlaubt)."""
        slot = int(ts // VERLAUF_RASTER_S) * VERLAUF_RASTER_S
        with self.lock:
            if self._slot is not None and slot != self._slot:
                self._abschliessen()
            if self._slot != slot:
                self._slot, self._summe, self._n = slot, [None] * len(werte), [0] * len(werte)
            for i, v in enumerate(werte):
                if v is None:
                    continue
                self._summe[i] = (self._summe[i] or 0.0) + v
                self._n[i] += 1

    def _abschliessen(self):
        if self._slot is None:
            return
        p = [self._slot] + [round(s / n, 2) if n else None for s, n in zip(self._summe, self._n)]
        self.punkte.append(p)
        grenze = time.time() - VERLAUF_STUNDEN * 3600
        while self.punkte and self.punkte[0][0] < grenze:
            self.punkte.pop(0)

    def get(self, stunden):
        grenze = time.time() - stunden * 3600
        with self.lock:
            return [p for p in self.punkte if p[0] >= grenze]

    def speichern(self):
        with self.lock:
            daten = list(self.punkte)
        try:
            _atomar_schreiben(self.pfad, daten)
        except OSError:
            pass
