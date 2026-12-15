"""Reiter „Diagramme“ – Diagramme aus MQTT-Topics im Format des MQTT-Dashboard-MK4.

Die Konfiguration kann aus einer config.json des MQTT-Dashboard-MK4 übernommen werden
(Diagramme, Gruppen, virtuelle Topics, Standard-Zeitraum). Gespeichert wird sie in
config.json unter energie.reiter:

    {"spalten": 2, "standard_h": 24,
     "gruppen":   [{"id": "grp1", "name": "Keller", "farbe": "#4aa3ff"}],
     "diagramme": [{"id": "chart1", "name": "...", "gruppe": "grp1"|None, "hoehe": "s"|"m"|"l",
                    "einheit": "°C", "y_min": None, "y_max": None, "y2_min": None, "y2_max": None,
                    "stufen": False, "fuellen": False, "zeitraum_h": None|1|6|12|24|48|72,
                    "serien": [{"topic": "...", "name": "", "farbe": "#ff9142", "einheit": "",
                                "achse": "auto"|"links"|"rechts", "json_pfad": "", "faktor": 1}]}],
     "virtuell":  [{"id": "vt1", "name": "haus/summe", "quellen": ["a/b", "c/d"],
                    "formel": "a+b", "einheit": "W"}]}

Diagrammhöhen wie im MK4: klein 160 px, mittel 240 px, groß 360 px.
Aufzeichnung: Minutenmittel je Topic, 72 Stunden, Datei daten/energie/reiter_diagramme.json.
"""

import ast
import json
import math
import os
import re
import threading
import time

from energie.messstellen import _topic_ok, zahl_lesen

HOEHEN = {"s": 160, "m": 240, "l": 360}
ZEITEN_H = (1, 6, 12, 24, 48, 72)
SPALTEN = (1, 2, 3, 4)
STUNDEN = 72
MAX_DIAGRAMME = 60
MAX_SERIEN = 12
MAX_GRUPPEN = 30
MAX_VIRTUELL = 40
MAX_PUNKTE_AUSGABE = 900
# Farbpalette des MQTT-Dashboard-MK4
FARBEN = ("#ff9142", "#3ddc97", "#4aa3ff", "#ff5d5d", "#e8b23d", "#b38cff",
          "#2ed3d3", "#ff7ac6", "#9aa5b1", "#7bd88f", "#c49a6c", "#5b8cff")
VARIABLEN = "abcdefgh"

DEFAULT_REITER = {"spalten": 2, "standard_h": 24, "gruppen": [], "diagramme": [], "virtuell": []}


# ----------------------------------------------------------------------------------------------
# Hilfen
# ----------------------------------------------------------------------------------------------
def _txt(v, n):
    return " ".join(str(v if v is not None else "").split())[:n]


def _farbe(v, ersatz):
    v = str(v or "").strip()
    return v.lower() if re.fullmatch(r"#[0-9a-fA-F]{6}", v) else ersatz


def _zahl_oder_none(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        f = float(str(v).replace(",", ".")) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _id(v, praefix, vergeben):
    v = str(v or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", v) or v in vergeben:
        n = 1
        while f"{praefix}{n}" in vergeben:
            n += 1
        v = f"{praefix}{n}"
    vergeben.add(v)
    return v


def wert_lesen(payload, pfad=""):
    """Wie messstellen.zahl_lesen, zusätzlich Dezimalkomma ("21,5") wie im MK4."""
    try:
        return zahl_lesen(payload, pfad)
    except ValueError:
        if pfad:
            raise
        text = payload.decode("utf-8", "replace").strip() if isinstance(payload, (bytes, bytearray)) else str(payload).strip()
        if text.count(",") == 1 and "." not in text:
            v = float(text.replace(",", "."))
            if math.isfinite(v):
                return v
        raise


# ----------------------------------------------------------------------------------------------
# Sichere Formeln für virtuelle Topics (gleiche Regeln wie im MQTT-Dashboard-MK4)
# ----------------------------------------------------------------------------------------------
FUNKTIONEN = {
    "abs": abs, "min": min, "max": max, "round": round, "pow": pow,
    "sqrt": math.sqrt, "log": math.log, "log10": math.log10, "exp": math.exp,
    "floor": math.floor, "ceil": math.ceil, "sin": math.sin, "cos": math.cos, "tan": math.tan,
}
KONSTANTEN = {"pi": math.pi}
_ERLAUBT = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp,
    ast.Call, ast.Name, ast.Load, ast.Constant,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
)


def formel_kompilieren(formel, n_var):
    formel = (formel or "").strip()
    if not formel:
        raise ValueError("Formel fehlt")
    if len(formel) > 500:
        raise ValueError("Formel zu lang")
    try:
        baum = ast.parse(formel, mode="eval")
    except SyntaxError:
        raise ValueError("Formel ist syntaktisch ungültig")
    namen = set(VARIABLEN[:n_var])
    for k in ast.walk(baum):
        if not isinstance(k, _ERLAUBT):
            raise ValueError(f"nicht erlaubter Ausdruck: {type(k).__name__}")
        if isinstance(k, ast.Constant) and (isinstance(k.value, bool) or not isinstance(k.value, (int, float))):
            raise ValueError("nur Zahlen als Konstanten erlaubt")
        if isinstance(k, ast.Name) and k.id not in namen and k.id not in FUNKTIONEN and k.id not in KONSTANTEN:
            raise ValueError(f"unbekannter Name „{k.id}“ (erlaubt: {', '.join(sorted(namen)) or '–'})")
        if isinstance(k, ast.Call):
            if not isinstance(k.func, ast.Name) or k.func.id not in FUNKTIONEN or k.keywords:
                raise ValueError("nur die erlaubten Funktionen ohne Schlüsselwörter")
        if isinstance(k, ast.BinOp) and isinstance(k.op, ast.Pow) and isinstance(k.right, ast.Constant) \
                and isinstance(k.right.value, (int, float)) and abs(k.right.value) > 100:
            raise ValueError("Exponent zu groß (max. 100)")
    return compile(baum, "<formel>", "eval")


def formel_rechnen(code, werte):
    env = dict(FUNKTIONEN)
    env.update(KONSTANTEN)
    env.update(dict(zip(VARIABLEN, werte)))
    v = float(eval(code, {"__builtins__": {}}, env))  # noqa: S307 – per AST geprüft
    if not math.isfinite(v):
        raise ValueError("Ergebnis ist keine endliche Zahl")
    return v


# ----------------------------------------------------------------------------------------------
# Prüfen
# ----------------------------------------------------------------------------------------------
def pruefen(r):
    """Konfiguration des Reiters prüfen -> (bereinigt, fehler)."""
    fehler = []
    if not isinstance(r, dict):
        return json.loads(json.dumps(DEFAULT_REITER)), ([] if r is None else ["Diagramme: ungültige Konfiguration"])
    out = {"spalten": r.get("spalten") if r.get("spalten") in SPALTEN else 2}
    try:
        sh = int(r.get("standard_h") or 24)
    except (TypeError, ValueError):
        sh = 24
    out["standard_h"] = sh if sh in ZEITEN_H else 24

    vergeben, gruppen = set(), []
    for i, g in enumerate((r.get("gruppen") or [])[:MAX_GRUPPEN] if isinstance(r.get("gruppen"), list) else []):
        if not isinstance(g, dict):
            continue
        name = _txt(g.get("name"), 60)
        if not name:
            continue
        gruppen.append({"id": _id(g.get("id"), "grp", vergeben), "name": name,
                        "farbe": _farbe(g.get("farbe"), FARBEN[i % len(FARBEN)])})
    out["gruppen"] = gruppen
    gids = {g["id"] for g in gruppen}

    vergeben, virt = set(), []
    for v in (r.get("virtuell") or [])[:MAX_VIRTUELL] if isinstance(r.get("virtuell"), list) else []:
        if not isinstance(v, dict):
            continue
        name = str(v.get("name") or "").strip()[:200]
        quellen = [str(q).strip()[:200] for q in (v.get("quellen") or []) if str(q or "").strip()][:len(VARIABLEN)]
        if not name or not quellen:
            fehler.append(f"Virtuelles Topic „{name or '?'}“: Name und mindestens ein Quell-Topic nötig")
            continue
        if not _topic_ok(name) or not all(_topic_ok(q) for q in quellen):
            fehler.append(f"Virtuelles Topic „{name}“: Topics dürfen kein # oder + enthalten")
            continue
        if name in quellen:
            fehler.append(f"Virtuelles Topic „{name}“ darf nicht von sich selbst abhängen")
            continue
        formel = str(v.get("formel") or "").strip()[:500]
        try:
            formel_kompilieren(formel, len(quellen))
        except ValueError as e:
            fehler.append(f"Virtuelles Topic „{name}“: {e}")
            continue
        virt.append({"id": _id(v.get("id"), "vt", vergeben), "name": name, "quellen": quellen,
                     "formel": formel, "einheit": _txt(v.get("einheit"), 16)})
    out["virtuell"] = virt

    vergeben, dia = set(), []
    for i, d in enumerate((r.get("diagramme") or []) if isinstance(r.get("diagramme"), list) else []):
        if not isinstance(d, dict):
            continue
        if len(dia) >= MAX_DIAGRAMME:
            fehler.append(f"Diagramme: höchstens {MAX_DIAGRAMME} – der Rest wurde nicht übernommen")
            break
        name = _txt(d.get("name"), 80) or f"Diagramm {i + 1}"
        serien = []
        for j, s in enumerate((d.get("serien") or []) if isinstance(d.get("serien"), list) else []):
            if not isinstance(s, dict):
                continue
            topic = str(s.get("topic") or "").strip()[:200]
            if not topic:
                continue
            if not _topic_ok(topic):
                fehler.append(f"{name}: Topic „{topic}“ darf kein # oder + enthalten")
                continue
            if len(serien) >= MAX_SERIEN:
                fehler.append(f"{name}: höchstens {MAX_SERIEN} Topics je Diagramm")
                break
            try:
                f = float(s.get("faktor", 1) if s.get("faktor") not in (None, "") else 1)
                if f == 0 or not math.isfinite(f) or abs(f) > 1e6:
                    raise ValueError
            except (TypeError, ValueError):
                fehler.append(f"{name}: Faktor ungültig")
                f = 1.0
            achse = s.get("achse") if s.get("achse") in ("auto", "links", "rechts") else "auto"
            serien.append({"topic": topic, "name": _txt(s.get("name"), 60),
                           "farbe": _farbe(s.get("farbe"), FARBEN[j % len(FARBEN)]),
                           "einheit": _txt(s.get("einheit"), 16), "achse": achse,
                           "json_pfad": str(s.get("json_pfad") or "").strip()[:100],
                           "faktor": int(f) if f == int(f) else f})
        if not serien:
            fehler.append(f"{name}: kein gültiges Topic – Diagramm nicht übernommen")
            continue
        y = {k: _zahl_oder_none(d.get(k)) for k in ("y_min", "y_max", "y2_min", "y2_max")}
        if y["y_min"] is not None and y["y_max"] is not None and y["y_min"] >= y["y_max"]:
            fehler.append(f"{name}: Y-Min links muss kleiner als Y-Max sein")
            y["y_min"] = y["y_max"] = None
        if y["y2_min"] is not None and y["y2_max"] is not None and y["y2_min"] >= y["y2_max"]:
            fehler.append(f"{name}: Y-Min rechts muss kleiner als Y-Max sein")
            y["y2_min"] = y["y2_max"] = None
        try:
            zr = int(d.get("zeitraum_h")) if d.get("zeitraum_h") not in (None, "", 0, "0") else None
        except (TypeError, ValueError):
            zr = None
        dia.append({"id": _id(d.get("id"), "chart", vergeben), "name": name,
                    "gruppe": d.get("gruppe") if d.get("gruppe") in gids else None,
                    "hoehe": d.get("hoehe") if d.get("hoehe") in HOEHEN else "m",
                    "einheit": _txt(d.get("einheit"), 16), **y,
                    "stufen": bool(d.get("stufen")), "fuellen": bool(d.get("fuellen")),
                    "zeitraum_h": zr if zr in ZEITEN_H else None, "serien": serien})
    out["diagramme"] = dia
    return out, fehler


# ----------------------------------------------------------------------------------------------
# Import / Export im Format des MQTT-Dashboard-MK4
# ----------------------------------------------------------------------------------------------
def _hsl_hex(v, ersatz):
    """MK4 v1.x speicherte Linienfarben als 'hsl(h,70%,50%)'."""
    import colorsys
    s = str(v or "").strip()
    if s.startswith("#"):
        return _farbe(s, ersatz)
    try:
        h, sat, li = [p.strip().rstrip("%") for p in s[s.index("(") + 1:s.index(")")].split(",")]
        r, g, b = colorsys.hls_to_rgb(float(h) / 360, float(li) / 100, float(sat) / 100)
        return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    except (ValueError, IndexError):
        return ersatz


def aus_mk4(j):
    """config.json des MQTT-Dashboard-MK4 (v2.x, auch v1.x mit "items") -> Reiter-Konfiguration.
    Gibt (reiter_roh, info) zurück; info zählt, was übernommen wurde. Wirft ValueError."""
    if not isinstance(j, dict):
        raise ValueError("Die Datei enthält kein JSON-Objekt")
    # eigener Export dieses Programms
    if isinstance(j.get("reiter"), dict):
        j = j["reiter"]
    if isinstance(j.get("diagramme"), list) and "charts" not in j:
        return j, {"diagramme": len(j["diagramme"]), "gruppen": len(j.get("gruppen") or []),
                   "virtuell": len(j.get("virtuell") or []), "ignoriert": 0, "format": "Energie-Dashboard"}
    charts, groups, vts = j.get("charts"), j.get("groups"), j.get("virtual_topics")
    ignoriert = len(j.get("widgets") or [])
    fmt = "MQTT-Dashboard-MK4"
    if charts is None and isinstance(j.get("items") or j.get("widgets"), list) and \
            any(isinstance(i, dict) and i.get("type") in ("chart", "group", "virtual") for i in (j.get("items") or j.get("widgets"))):
        # v1.x: alles in einer Liste "items"
        fmt = "MQTT-Dashboard v1"
        charts, groups, vts, ignoriert = [], [], [], 0
        for it in j.get("items") or j.get("widgets") or []:
            if not isinstance(it, dict):
                continue
            t = it.get("type")
            gid = None if it.get("group_id") in (None, "", "default") else it.get("group_id")
            if t == "group":
                groups.append({"id": it.get("id"), "name": it.get("name") or "Gruppe"})
            elif t == "virtual":
                vts.append({"id": it.get("id"), "name": it.get("vname"), "sources": it.get("sources") or [],
                            "formula": it.get("formula"), "unit": ""})
            elif t == "chart":
                charts.append({"id": it.get("id"), "name": it.get("name"), "group_id": gid,
                               "series": [{"topic": tp, "color": _hsl_hex(c, FARBEN[i % len(FARBEN)])}
                                          for i, (tp, c) in enumerate((it.get("topics") or {}).items())]})
            else:
                ignoriert += 1
    if not isinstance(charts, list):
        raise ValueError("Keine Diagramme gefunden – erwartet wird die config.json des MQTT-Dashboard-MK4 "
                         "(Einstellungen → Konfiguration herunterladen)")
    gruppen = [{"id": g.get("id"), "name": g.get("name"), "farbe": g.get("color")}
               for g in sorted((g for g in (groups or []) if isinstance(g, dict)), key=lambda g: g.get("order", 0))]
    achsen = {"left": "links", "right": "rechts", "auto": "auto"}
    dia = []
    for c in sorted((c for c in charts if isinstance(c, dict)), key=lambda c: c.get("order", 0)):
        dia.append({"id": c.get("id"), "name": c.get("name"), "gruppe": c.get("group_id"),
                    "hoehe": c.get("height") or "m", "einheit": c.get("unit") or "",
                    "y_min": c.get("y_min"), "y_max": c.get("y_max"), "y2_min": c.get("y2_min"), "y2_max": c.get("y2_max"),
                    "stufen": c.get("stepped"), "fuellen": c.get("fill"), "zeitraum_h": c.get("range_h"),
                    "serien": [{"topic": s.get("topic"), "name": s.get("label") or "", "farbe": s.get("color"),
                                "einheit": s.get("unit") or "", "achse": achsen.get(s.get("axis"), "auto")}
                               for s in (c.get("series") or []) if isinstance(s, dict)]})
    virt = [{"id": v.get("id"), "name": v.get("name"), "quellen": v.get("sources") or [],
             "formel": v.get("formula"), "einheit": v.get("unit") or ""}
            for v in (vts or []) if isinstance(v, dict)]
    roh = {"standard_h": j.get("default_range_h") or 24, "gruppen": gruppen, "diagramme": dia, "virtuell": virt}
    return roh, {"diagramme": len(dia), "gruppen": len(gruppen), "virtuell": len(virt),
                 "ignoriert": ignoriert, "format": fmt}


def zusammenfuehren(alt, neu):
    """Neue Diagramme/Gruppen/virtuelle Topics an eine bestehende Konfiguration anhängen
    (IDs, die es schon gibt, bekommen eine neue ID)."""
    out = json.loads(json.dumps(alt))
    gids = {g["id"] for g in out["gruppen"]}
    umbenannt = {}
    for g in neu.get("gruppen") or []:
        gid = g.get("id")
        if gid in gids:
            n = 1
            while f"grp{n}" in gids:
                n += 1
            umbenannt[gid] = f"grp{n}"
            g = dict(g, id=f"grp{n}")
        gids.add(g.get("id"))
        out["gruppen"].append(g)
    cids = {d["id"] for d in out["diagramme"]}
    for d in neu.get("diagramme") or []:
        d = dict(d, gruppe=umbenannt.get(d.get("gruppe"), d.get("gruppe")))
        if d.get("id") in cids:
            d["id"] = None          # pruefen() vergibt eine neue
        out["diagramme"].append(d)
    vnamen = {v["name"] for v in out["virtuell"]}
    vids = {v["id"] for v in out["virtuell"]}
    for v in neu.get("virtuell") or []:
        if v.get("name") in vnamen:
            continue
        if v.get("id") in vids:
            v = dict(v, id=None)
        out["virtuell"].append(v)
    return out


def nach_mk4(r):
    """Reiter-Konfiguration -> Ausschnitt einer config.json des MQTT-Dashboard-MK4
    (groups, charts, virtual_topics) – kann dort über „Konfiguration hochladen“ eingespielt werden."""
    achsen = {"links": "left", "rechts": "right", "auto": "auto"}
    return {
        "default_range_h": r.get("standard_h", 24),
        "groups": [{"id": g["id"], "name": g["name"], "color": g["farbe"], "order": i}
                   for i, g in enumerate(r.get("gruppen") or [])],
        "charts": [{"id": d["id"], "name": d["name"], "group_id": d["gruppe"],
                    "series": [{"topic": s["topic"], "label": s["name"], "color": s["farbe"],
                                "unit": s["einheit"], "axis": achsen.get(s["achse"], "auto")} for s in d["serien"]],
                    "unit": d["einheit"], "y_min": d["y_min"], "y_max": d["y_max"],
                    "y2_min": d["y2_min"], "y2_max": d["y2_max"], "height": d["hoehe"],
                    "stepped": d["stufen"], "fill": d["fuellen"], "range_h": d["zeitraum_h"], "order": i}
                   for i, d in enumerate(r.get("diagramme") or [])],
        "widgets": [],
        "virtual_topics": [{"id": v["id"], "name": v["name"], "sources": v["quellen"],
                            "formula": v["formel"], "unit": v["einheit"]} for v in r.get("virtuell") or []],
    }


# ----------------------------------------------------------------------------------------------
# Aufzeichnung
# ----------------------------------------------------------------------------------------------
def _schluessel(s, stufen=False):
    """Speicher-Schlüssel einer Linie. Stufen-Diagramme (Schaltzustände 0/1) speichern je Minute
    den letzten Wert statt des Mittelwerts, damit keine Zwischenwerte wie 0,5 entstehen."""
    k = s["topic"]
    if s.get("json_pfad") or float(s.get("faktor", 1)) != 1:
        k = f"{k}|{s.get('json_pfad', '')}|{s.get('faktor', 1)}"
    return k + "|stufe" if stufen else k


class ReiterSpeicher:
    """Minutenmittel je Topic (bzw. Topic + JSON-Feld + Faktor) für den Reiter Diagramme,
    inkl. virtueller Topics (Formel aus anderen Topics)."""

    def __init__(self, pfad, cfg_getter):
        self.pfad = pfad
        self.cfg_getter = cfg_getter       # liefert energie["reiter"]
        self.lock = threading.Lock()
        self.punkte = {}        # schluessel -> [[minute_ts, wert], ...]
        self.offen = {}         # schluessel -> [minute_ts, summe, anzahl]
        self.letzt = {}         # schluessel -> (ts, wert, fehler)
        self.roh = {}           # topic -> letzter Zahlenwert (für virtuelle Topics)
        self._formeln = (None, {}, {})   # (cfg-Kennung, {quelle: [(vt, code)]}, {vt_id: fehler})
        self._geaendert = False
        self.laden()

    def _cfg(self):
        return self.cfg_getter() or DEFAULT_REITER

    def _virtuelle(self):
        c = self._cfg()
        kennung = json.dumps(c.get("virtuell") or [], sort_keys=True)
        if self._formeln[0] != kennung:
            nach_quelle, fehler = {}, {}
            for v in c.get("virtuell") or []:
                try:
                    code = formel_kompilieren(v["formel"], len(v["quellen"]))
                except ValueError as e:
                    fehler[v["id"]] = str(e)
                    continue
                for q in v["quellen"]:
                    nach_quelle.setdefault(q, []).append((v, code))
            self._formeln = (kennung, nach_quelle, fehler)
        return self._formeln

    def topics(self):
        c = self._cfg()
        virt = {v["name"] for v in c.get("virtuell") or []}
        t = {s["topic"] for d in c.get("diagramme") or [] for s in d["serien"] if s["topic"] not in virt}
        for v in c.get("virtuell") or []:
            t.update(q for q in v["quellen"] if q not in virt)
        return sorted(t)

    def nachricht(self, topic, payload, now=None, tiefe=0):
        now = now or time.time()
        c = self._cfg()
        serien = [(s, d["stufen"]) for d in c.get("diagramme") or [] for s in d["serien"] if s["topic"] == topic]
        _, nach_quelle, _ = self._virtuelle()
        if not serien and topic not in nach_quelle:
            return
        erledigt = set()
        for s, stufen in serien:
            k = _schluessel(s, stufen)
            if k in erledigt:
                continue
            erledigt.add(k)
            try:
                v = wert_lesen(payload, s.get("json_pfad", "")) * float(s.get("faktor", 1))
            except (ValueError, TypeError) as e:
                with self.lock:
                    alt = self.letzt.get(k)
                    self.letzt[k] = (alt[0], alt[1], str(e)[:80]) if alt else (None, None, str(e)[:80])
                continue
            with self.lock:
                self.letzt[k] = (now, v, "")
                self._eintragen(k, now, v, stufen)
        if topic in nach_quelle and tiefe < 4:
            try:
                self.roh[topic] = wert_lesen(payload)
            except (ValueError, TypeError):
                return
            for vt, code in nach_quelle[topic]:
                werte = [self.roh.get(q) for q in vt["quellen"]]
                if any(w is None for w in werte):
                    continue
                try:
                    erg = formel_rechnen(code, werte)
                except Exception as e:  # noqa: BLE001 – Rechenfehler (z. B. Division durch 0) nur anzeigen
                    with self.lock:
                        self.letzt["virt:" + vt["id"]] = (now, None, f"Rechenfehler: {e}"[:80])
                    continue
                with self.lock:
                    self.letzt["virt:" + vt["id"]] = (now, erg, "")
                self.nachricht(vt["name"], ("%.6f" % erg).rstrip("0").rstrip("."), now, tiefe + 1)

    def _eintragen(self, k, now, v, stufen=False):
        minute = int(now // 60) * 60
        o = self.offen.get(k)
        if o and o[0] != minute:
            self._abschliessen(k)
            o = None
        if not o:
            self.offen[k] = [minute, v, 1]
        elif stufen:
            o[1], o[2] = v, 1
        else:
            o[1] += v
            o[2] += 1

    def _abschliessen(self, k):
        o = self.offen.pop(k, None)
        if not o:
            return
        lst = self.punkte.setdefault(k, [])
        lst.append([o[0], round(o[1] / o[2], 4)])
        grenze = time.time() - STUNDEN * 3600
        if lst[0][0] < grenze:
            self.punkte[k] = [p for p in lst if p[0] >= grenze]
        self._geaendert = True

    @staticmethod
    def _verdichten(pk, n, stufen=False):
        if len(pk) <= n:
            return pk
        schritt = -(-len(pk) // n)
        out = []
        for i in range(0, len(pk), schritt):
            g = pk[i:i + schritt]
            if stufen:          # Schaltwechsel behalten
                out.extend(p for j, p in enumerate(g) if j == 0 or p[1] != g[j - 1][1])
            else:
                out.append([g[0][0], round(sum(p[1] for p in g) / len(g), 4)])
        return out

    def daten(self, stunden=24):
        """Alle Diagramme mit Punkten der letzten `stunden` (je Diagramm ggf. eigener Zeitraum)."""
        stunden = max(1.0, min(float(STUNDEN), float(stunden)))
        c = self._cfg()
        jetzt = time.time()
        _, _, vfehler = self._virtuelle()
        vnamen = {v["name"]: v for v in c.get("virtuell") or []}
        out = []
        with self.lock:
            for d in c.get("diagramme") or []:
                h = d["zeitraum_h"] or stunden
                von = jetzt - h * 3600
                serien = []
                for s in d["serien"]:
                    k = _schluessel(s, d["stufen"])
                    pk = [p for p in self.punkte.get(k, []) if p[0] >= von]
                    o = self.offen.get(k)
                    if o and o[0] >= von:
                        pk = pk + [[o[0], round(o[1] / o[2], 4)]]
                    lt = self.letzt.get(k)
                    fehler = lt[2] if lt else ""
                    vt = vnamen.get(s["topic"])
                    if vt and not lt:
                        fehler = vfehler.get(vt["id"]) or (self.letzt.get("virt:" + vt["id"]) or (0, 0, ""))[2] \
                            or "virtuell – wartet auf alle Quell-Topics"
                    serien.append({"topic": s["topic"], "name": s["name"] or s["topic"], "farbe": s["farbe"],
                                   "einheit": s["einheit"] or d["einheit"] or (vt["einheit"] if vt else ""),
                                   "achse": s["achse"], "virtuell": bool(vt),
                                   "punkte": self._verdichten(pk, MAX_PUNKTE_AUSGABE, d["stufen"]),
                                   "aktuell": lt[1] if lt else None, "zeit": lt[0] if lt else None, "fehler": fehler})
                out.append({"id": d["id"], "stunden": h, "serien": serien})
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
        c = self._cfg()
        gueltig = {_schluessel(s, d["stufen"]) for d in c.get("diagramme") or [] for s in d["serien"]}
        with self.lock:
            for k in list(self.punkte):
                if k not in gueltig:
                    del self.punkte[k]
                    self._geaendert = True
            if not self._geaendert:
                return
            daten = {"punkte": {k: list(v) for k, v in self.punkte.items()}}
            self._geaendert = False
        try:
            os.makedirs(os.path.dirname(self.pfad), exist_ok=True)
            tmp = self.pfad + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(daten, f, separators=(",", ":"))
            os.replace(tmp, self.pfad)
        except OSError:
            pass
