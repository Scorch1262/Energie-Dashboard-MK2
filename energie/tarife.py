"""Zwei Stromverträge (Haushalt und Wärmepumpe) mit frei wählbarem Namen.

Preisarten
- dynamisch: Börsenpreis (EPEX Day-Ahead, 15 min, gleiche Quelle wie Smart-Laden)
             + Aufschlag (Netzentgelt, Umlagen, Steuern, Anbieter) → zzgl. MwSt
- fest:      fester Arbeitspreis (brutto)
- mqtt:      Preis kommt per MQTT (z. B. aus einer Tibber-Anbindung), ct/kWh × Faktor
Fehlt der Börsen- bzw. MQTT-Preis, wird der feste Preis als Ersatz verwendet (gekennzeichnet).
"""

import copy
import math
import time

ARTEN = {"dynamisch": "Dynamisch (Börsenpreis + Aufschlag)", "fest": "Fester Arbeitspreis",
         "mqtt": "Preis per MQTT"}
TARIF_IDS = ("haus", "wp")

DEFAULT_TARIF = {"name": "", "art": "dynamisch", "aufschlag_ct": 18.0, "mwst_pct": 19, "fest_ct": 30.0,
                 "grundpreis_eur_monat": 0.0, "mqtt_topic": "", "mqtt_pfad": "", "mqtt_faktor": 1,
                 "laedt_speicher": False}
DEFAULT_TARIFE = {
    "haus": dict(DEFAULT_TARIF, name="Haushalt", laedt_speicher=True),
    "wp": dict(DEFAULT_TARIF, name="Wärmepumpe", aufschlag_ct=12.0, fest_ct=25.0),
    "einspeisung_ct": 0.0,
}

REGELN = {  # Feld -> (Typ, min, max)
    "name": (str, 1, 40), "art": (str, 1, 20), "aufschlag_ct": (float, -20, 100), "mwst_pct": (float, 0, 30),
    "fest_ct": (float, 0, 200), "grundpreis_eur_monat": (float, 0, 500), "mqtt_topic": (str, 0, 200),
    "mqtt_pfad": (str, 0, 100), "mqtt_faktor": (float, -1000, 1000), "laedt_speicher": (bool, 0, 0),
}
FELDNAMEN = {"name": "Name", "art": "Preisart", "aufschlag_ct": "Aufschlag", "mwst_pct": "MwSt",
             "fest_ct": "Fester Preis", "grundpreis_eur_monat": "Grundpreis", "mqtt_topic": "MQTT-Topic",
             "mqtt_pfad": "JSON-Feld", "mqtt_faktor": "Faktor", "laedt_speicher": "lädt Speicher"}


def pruefen(t):
    """Tarife prüfen und bereinigen -> (bereinigt, fehlerliste)."""
    out = copy.deepcopy(DEFAULT_TARIFE)
    fehler = []
    if not isinstance(t, dict):
        return out, ([] if t is None else ["Tarife ungültig"])
    for tid in TARIF_IDS:
        src = t.get(tid) if isinstance(t.get(tid), dict) else {}
        ziel = out[tid]
        for k, (typ, lo, hi) in REGELN.items():
            if k not in src:
                continue
            v = src[k]
            try:
                if typ is bool:
                    if not isinstance(v, bool):
                        raise ValueError
                elif typ is float:
                    if isinstance(v, bool) or v is None:
                        raise ValueError
                    v = float(v)
                    if not math.isfinite(v) or not lo <= v <= hi:
                        raise ValueError
                    v = int(v) if v == int(v) else round(v, 4)
                else:
                    v = str(v).strip()
                    if not lo <= len(v) <= hi:
                        raise ValueError
                ziel[k] = v
            except (TypeError, ValueError):
                bereich = f" (erlaubt {lo}–{hi})" if typ is float else ""
                fehler.append(f"Tarif {ziel['name']}: {FELDNAMEN[k]} ungültig{bereich}")
        if ziel["art"] not in ARTEN:
            fehler.append(f"Tarif {ziel['name']}: Preisart unbekannt")
            ziel["art"] = "dynamisch"
        if any(c in ziel["mqtt_topic"] for c in "#+"):
            fehler.append(f"Tarif {ziel['name']}: MQTT-Topic darf kein # oder + enthalten")
            ziel["mqtt_topic"] = ""
        if ziel["mqtt_faktor"] == 0:
            ziel["mqtt_faktor"] = 1
        if ziel["art"] == "mqtt" and not ziel["mqtt_topic"]:
            fehler.append(f"Tarif {ziel['name']}: Für „Preis per MQTT“ bitte ein Topic eintragen")
    try:
        v = float(t.get("einspeisung_ct", out["einspeisung_ct"]))
        if not 0 <= v <= 100:
            raise ValueError
        out["einspeisung_ct"] = int(v) if v == int(v) else round(v, 4)
    except (TypeError, ValueError):
        fehler.append("Einspeisevergütung ungültig (erlaubt 0–100 ct/kWh)")
    out["haus"]["laedt_speicher"] = bool(out["haus"]["laedt_speicher"])
    out["wp"]["laedt_speicher"] = False      # der WP-Vertrag kann den Speicher nicht laden (anderer Zweig)
    return out, fehler


def endpreis_dynamisch(eur_mwh, t):
    return (eur_mwh / 10.0 + float(t["aufschlag_ct"])) * (1 + float(t["mwst_pct"]) / 100.0)


def preis(t, ts, spot_fn, mqtt_fn=None):
    """Arbeitspreis brutto in ct/kWh -> (preis, quelle). quelle: 'boerse', 'fest', 'mqtt', 'ersatz'."""
    if t["art"] == "dynamisch":
        s = spot_fn(ts) if spot_fn else None
        if s is not None:
            return round(endpreis_dynamisch(s, t), 3), "boerse"
        return float(t["fest_ct"]), "ersatz"
    if t["art"] == "mqtt":
        v = mqtt_fn() if mqtt_fn else None
        if v is not None and math.isfinite(v):
            return round(float(v), 3), "mqtt"
        return float(t["fest_ct"]), "ersatz"
    return float(t["fest_ct"]), "fest"


def preiskurve(t, slots, von, bis):
    """Preisverlauf eines dynamischen Tarifs aus den Börsen-Viertelstunden [(start, ende, eur_mwh)]."""
    if t["art"] != "dynamisch":
        return [[von, bis, float(t["fest_ct"])]]
    return [[s, e, round(endpreis_dynamisch(v, t), 2)] for s, e, v in slots if e > von and s < bis]


def grundpreis_tag(t):
    return float(t["grundpreis_eur_monat"]) * 12.0 / 365.0


def tag_beginn(ts=None):
    lt = time.localtime(ts if ts is not None else time.time())
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
