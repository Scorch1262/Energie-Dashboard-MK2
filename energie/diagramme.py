"""Eigene Diagramme aus MQTT-Topics für die Reiter Solar und Heizung.

Konfiguration (energie.diagramme), je Diagramm:
    {"id": "d1", "bereich": "solar"|"heizung", "titel": "...", "einheit": "°C",
     "serien": [{"name": "...", "topic": "...", "json_pfad": "", "faktor": 1, "farbe": "#facc15", "einheit": ""}]}
Jede Linie kann eine eigene Einheit haben (leer = Einheit des Diagramms); je Einheit gibt es eine eigene Achse.

Aufzeichnung: je Serie ein Punkt pro Minute (Mittelwert der Nachrichten dieser Minute),
die letzten 72 Stunden; gespeichert in daten/energie/diagramme.json.
"""

import json
import math
import os
import re
import threading
import time

from energie.messstellen import zahl_lesen, _topic_ok

BEREICHE = {"solar": "Solar", "heizung": "Heizung"}
MAX_DIAGRAMME = 12
MAX_SERIEN = 6
STUNDEN = 72
FARBEN = ("#facc15", "#2dd4bf", "#f97316", "#a78bfa", "#3b82f6", "#f472b6")


def pruefen(lst):
    """Diagramm-Liste prüfen -> (bereinigt, fehler)."""
    fehler, out, ids = [], [], set()
    if lst is None:
        return [], []
    if not isinstance(lst, list):
        return [], ["Diagramme ungültig"]
    for i, d in enumerate(lst[:MAX_DIAGRAMME]):
        if not isinstance(d, dict):
            continue
        titel = " ".join(str(d.get("titel") or "").split())[:40] or f"Diagramm {i + 1}"
        did = str(d.get("id") or "")
        if not re.fullmatch(r"d\d{1,4}", did) or did in ids:
            n = 1
            while f"d{n}" in ids or any(isinstance(x, dict) and x.get("id") == f"d{n}" and x is not d for x in lst):
                n += 1
            did = f"d{n}"
        ids.add(did)
        bereich = d.get("bereich") if d.get("bereich") in BEREICHE else "solar"
        serien = []
        for j, s in enumerate((d.get("serien") or [])[:MAX_SERIEN] if isinstance(d.get("serien"), list) else []):
            if not isinstance(s, dict):
                continue
            topic = str(s.get("topic") or "").strip()
            if not topic:
                continue
            if not _topic_ok(topic):
                fehler.append(f"{titel}: Topic „{topic}“ darf kein # oder + enthalten")
                continue
            try:
                f = float(s.get("faktor", 1))
                if f == 0 or not math.isfinite(f) or abs(f) > 1e6:
                    raise ValueError
            except (TypeError, ValueError):
                fehler.append(f"{titel}: Faktor ungültig")
                f = 1.0
            farbe = str(s.get("farbe") or "")
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", farbe):
                farbe = FARBEN[j % len(FARBEN)]
            serien.append({"name": " ".join(str(s.get("name") or "").split())[:30] or topic.split("/")[-1][:30],
                           "topic": topic[:200], "json_pfad": str(s.get("json_pfad") or "").strip()[:100],
                           "faktor": int(f) if f == int(f) else f, "farbe": farbe.lower(),
                           "einheit": str(s.get("einheit") or "").strip()[:10]})
        out.append({"id": did, "bereich": bereich, "titel": titel,
                     "einheit": str(d.get("einheit") or "").strip()[:10], "serien": serien})
    return out, fehler


class DiagrammSpeicher:
    """Nimmt MQTT-Werte entgegen und bildet Minutenmittel je Serie (Schlüssel "id:index")."""

    def __init__(self, pfad, cfg_getter):
        self.pfad = pfad
        self.cfg_getter = cfg_getter
        self.lock = threading.Lock()
        self.punkte = {}        # key -> [[minute_ts, wert], ...]
        self.offen = {}         # key -> [minute_ts, summe, anzahl]
        self.letzt = {}         # key -> (ts, wert, fehler)
        self._geaendert = False
        self.laden()

    def _liste(self):
        return self.cfg_getter().get("diagramme") or []

    def topics(self):
        return sorted({s["topic"] for d in self._liste() for s in d["serien"]})

    def nachricht(self, topic, payload, now=None):
        now = now or time.time()
        for d in self._liste():
            for i, s in enumerate(d["serien"]):
                if s["topic"] != topic:
                    continue
                key = f"{d['id']}:{i}"
                try:
                    v = zahl_lesen(payload, s["json_pfad"]) * float(s["faktor"])
                except (ValueError, TypeError) as e:
                    with self.lock:
                        alt = self.letzt.get(key)
                        self.letzt[key] = (alt[0], alt[1], str(e)[:80]) if alt else (None, None, str(e)[:80])
                    continue
                with self.lock:
                    self.letzt[key] = (now, v, "")
                    self._eintragen(key, now, v)

    def _eintragen(self, key, now, v):
        minute = int(now // 60) * 60
        o = self.offen.get(key)
        if o and o[0] != minute:
            self._abschliessen(key)
            o = None
        if not o:
            self.offen[key] = [minute, v, 1]
        else:
            o[1] += v
            o[2] += 1

    def _abschliessen(self, key):
        o = self.offen.pop(key, None)
        if not o:
            return
        lst = self.punkte.setdefault(key, [])
        lst.append([o[0], round(o[1] / o[2], 4)])
        grenze = time.time() - STUNDEN * 3600
        if lst and lst[0][0] < grenze:
            self.punkte[key] = [p for p in lst if p[0] >= grenze]
        self._geaendert = True

    def daten(self, bereich, stunden=24):
        """Diagramme eines Bereichs mit Punkten der letzten `stunden`."""
        stunden = max(1, min(STUNDEN, float(stunden)))
        von = time.time() - stunden * 3600
        out = []
        with self.lock:
            for d in self._liste():
                if d["bereich"] != bereich:
                    continue
                serien = []
                for i, s in enumerate(d["serien"]):
                    key = f"{d['id']}:{i}"
                    pk = [p for p in self.punkte.get(key, []) if p[0] >= von]
                    o = self.offen.get(key)
                    if o and o[0] >= von:
                        pk = pk + [[o[0], round(o[1] / o[2], 4)]]
                    lt = self.letzt.get(key)
                    serien.append({"name": s["name"], "farbe": s["farbe"], "topic": s["topic"], "punkte": pk,
                                   "einheit": s.get("einheit") or d["einheit"],
                                   "aktuell": lt[1] if lt else None, "zeit": lt[0] if lt else None,
                                   "fehler": lt[2] if lt else ""})
                out.append({"id": d["id"], "titel": d["titel"], "einheit": d["einheit"], "serien": serien})
        return out

    def laden(self):
        try:
            with open(self.pfad, encoding="utf-8") as f:
                j = json.load(f)
            grenze = time.time() - STUNDEN * 3600
            self.punkte = {k: [p for p in v if isinstance(p, list) and len(p) == 2 and p[0] >= grenze]
                           for k, v in (j.get("punkte") or {}).items() if isinstance(v, list)}
        except (OSError, ValueError, AttributeError):
            self.punkte = {}

    def speichern(self):
        with self.lock:
            # Serien ohne Konfiguration (gelöschte Diagramme) verwerfen
            gueltig = {f"{d['id']}:{i}" for d in self._liste() for i in range(len(d["serien"]))}
            for k in list(self.punkte):
                if k not in gueltig:
                    del self.punkte[k]
                    self._geaendert = True
            if not self._geaendert:
                return
            daten = {"punkte": self.punkte}
            self._geaendert = False
        try:
            os.makedirs(os.path.dirname(self.pfad), exist_ok=True)
            tmp = self.pfad + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(daten, f, separators=(",", ":"))
            os.replace(tmp, self.pfad)
        except OSError:
            pass
