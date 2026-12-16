"""Zwei Stromverträge (Haushalt und Wärmepumpe) mit frei wählbarem Namen.

Preisarten
- dynamisch: Börsenpreis (EPEX Day-Ahead, 15 min, gleiche Quelle wie Smart-Laden)
             + Aufschlag (Netzentgelt, Umlagen, Steuern, Anbieter) → zzgl. MwSt
- fest:      fester Arbeitspreis (brutto)
- mqtt:      Preis kommt per MQTT (z. B. aus einer Tibber-Anbindung), ct/kWh × Faktor
Fehlt der Börsen- bzw. MQTT-Preis, wird der feste Preis als Ersatz verwendet (gekennzeichnet).

Preisbestandteile (optional, „bestandteile“: true)
Statt Aufschlag/MwSt bzw. pauschalem Grundpreis werden die Werte wie auf dem Preisblatt des Anbieters
eingetragen, in Zeiträumen mit Stichtag („gültig ab“), z. B. bis 31.12.2026 und ab 1.1.2027. Je Zeitraum:
  angabe  "brutto" (Standard) oder "netto" – netto wird mit der MwSt des Vertrags hochgerechnet
  modus   "einzeln" (Standard): Arbeitspreis-Bestandteile (ct/kWh) und Grundpreis-Bestandteile
                     (Anbieter €/Monat, Netzentgelt und Messentgelt je €/Monat oder €/Jahr)
          "summe":   nur Verbrauchspreis gesamt (ct/kWh) und Grundpreis gesamt (€/Monat) –
                     für Preisblätter, die nur die Summen nennen
  dynamisch: Arbeitspreis = Börsenpreis × (1 + MwSt) + Verbrauchspreis brutto
  alle Arten: Grundpreis je Tag = Grundpreis brutto €/Monat × 12 / 365
"""

import copy
import math
import time

ARTEN = {"dynamisch": "Dynamisch (Börsenpreis + Aufschlag)", "fest": "Fester Arbeitspreis",
         "mqtt": "Preis per MQTT"}
TARIF_IDS = ("haus", "wp")
# Arbeitspreis-Bestandteile in ct/kWh brutto (Reihenfolge wie auf den üblichen Preisblättern)
ARBEIT = (("netzentgelt", "Netzentgelt (Verbrauchspreis)"), ("konzession", "Konzessionsabgabe"),
          ("stromsteuer", "Stromsteuer"), ("offshore", "Offshore-Netzumlage"), ("kwkg", "KWKG-Umlage"),
          ("stromnev", "Aufschlag für besondere Netznutzung (§ 19 StromNEV)"),
          ("beschaffung", "Versorgeranteil / Beschaffung (Verbrauchspreis)"), ("sonstiges", "Sonstiges / Anbieteraufschlag"))
# Grundpreis-Bestandteile; Netz- und Messentgelt wahlweise je Monat oder je Jahr
GRUND = (("anbieter_eur_monat", "Versorgeranteil / Anbieter (€/Monat)"),
         ("netz_eur_monat", "Netzentgelt Grundpreis (€/Monat)"), ("netz_eur_jahr", "Netzentgelt Grundpreis (€/Jahr)"),
         ("mess_eur_monat", "Messentgelte (€/Monat)"), ("mess_eur_jahr", "Messentgelte (€/Jahr)"))
MAX_PERIODEN = 6

DEFAULT_TARIF = {"name": "", "art": "dynamisch", "aufschlag_ct": 18.0, "mwst_pct": 19, "fest_ct": 30.0,
                 "grundpreis_eur_monat": 0.0, "mqtt_topic": "", "mqtt_pfad": "", "mqtt_faktor": 1,
                 "laedt_speicher": False, "bestandteile": False, "perioden": []}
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
    for tid in TARIF_IDS:
        src = t.get(tid) if isinstance(t.get(tid), dict) else {}
        out[tid]["bestandteile"] = bool(src.get("bestandteile", out[tid]["bestandteile"]))
        out[tid]["perioden"], f = perioden_pruefen(src.get("perioden", out[tid]["perioden"]), out[tid]["name"])
        fehler += f
        if out[tid]["bestandteile"] and not out[tid]["perioden"]:
            fehler.append(f"Tarif {out[tid]['name']}: Für Preisbestandteile mindestens einen Zeitraum anlegen")
            out[tid]["bestandteile"] = False
    out["haus"]["laedt_speicher"] = bool(out["haus"]["laedt_speicher"])
    out["wp"]["laedt_speicher"] = False      # der WP-Vertrag kann den Speicher nicht laden (anderer Zweig)
    return out, fehler


def _datum_ok(d):
    try:
        time.strptime(d, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def perioden_pruefen(lst, name):
    """Zeiträume mit Preisbestandteilen prüfen -> (liste sortiert nach Stichtag, fehler)."""
    fehler, out = [], []
    if not isinstance(lst, list):
        return [], ([] if lst is None else [f"Tarif {name}: Zeiträume ungültig"])
    for p in lst[:MAX_PERIODEN]:
        if not isinstance(p, dict):
            continue
        ab = str(p.get("ab") or "").strip()
        if ab and not _datum_ok(ab):
            fehler.append(f"Tarif {name}: Datum „{ab}“ ungültig (JJJJ-MM-TT)")
            continue
        arbeit = {}
        src = p.get("arbeit") if isinstance(p.get("arbeit"), dict) else {}
        for k, _ in ARBEIT:
            try:
                v = float(src.get(k) or 0)
                if not math.isfinite(v) or not -50 <= v <= 100:
                    raise ValueError
            except (TypeError, ValueError):
                fehler.append(f"Tarif {name}: Bestandteil {k} ungültig (−50…100 ct/kWh)")
                v = 0.0
            arbeit[k] = round(v, 4)
        g = {}
        for k, _ in GRUND:
            try:
                v = float(p.get(k) or 0)
                if not math.isfinite(v) or not 0 <= v <= 5000:
                    raise ValueError
            except (TypeError, ValueError):
                fehler.append(f"Tarif {name}: Grundpreis-Bestandteil {k} ungültig (0…5000)")
                v = 0.0
            g[k] = round(v, 4)
        summen = {}
        for k, hi in (("arbeit_summe_ct", 150), ("grund_summe_eur_monat", 500)):
            try:
                v = float(p.get(k) or 0)
                if not math.isfinite(v) or not 0 <= v <= hi:
                    raise ValueError
            except (TypeError, ValueError):
                fehler.append(f"Tarif {name}: {'Verbrauchspreis' if k.startswith('arbeit') else 'Grundpreis'} gesamt ungültig (0…{hi})")
                v = 0.0
            summen[k] = round(v, 4)
        out.append(dict({"ab": ab, "angabe": "netto" if p.get("angabe") == "netto" else "brutto",
                         "modus": "summe" if p.get("modus") == "summe" else "einzeln", "arbeit": arbeit},
                        **g, **summen))
    out.sort(key=lambda p: p["ab"])
    if len({p["ab"] for p in out}) != len(out):
        fehler.append(f"Tarif {name}: zwei Zeiträume mit demselben Stichtag")
    return out, fehler


def periode(t, ts=None):
    """Gültiger Zeitraum mit Preisbestandteilen zum Zeitpunkt ts (sonst None)."""
    if not t.get("bestandteile") or not t.get("perioden"):
        return None
    tag = time.strftime("%Y-%m-%d", time.localtime(ts if ts is not None else time.time()))
    gueltig = [p for p in t["perioden"] if not p["ab"] or p["ab"] <= tag]
    return gueltig[-1] if gueltig else t["perioden"][0]


def _faktor(p, t):
    """Umrechnung der eingetragenen Werte auf brutto (netto-Angaben × (1 + MwSt))."""
    return 1 + float(t.get("mwst_pct", 19)) / 100.0 if p.get("angabe") == "netto" else 1.0


def summe_arbeit(p, t=None):
    """Verbrauchspreis des Zeitraums in ct/kWh brutto (ohne Börsenpreis)."""
    if p.get("modus") == "summe":
        v = float(p.get("arbeit_summe_ct") or 0)
    else:
        v = sum(float(x) for x in p["arbeit"].values())
    return v * _faktor(p, t or {})


def grund_monat(p, t=None):
    """Grundpreis des Zeitraums in €/Monat brutto."""
    if p.get("modus") == "summe":
        v = float(p.get("grund_summe_eur_monat") or 0)
    else:
        v = (float(p.get("anbieter_eur_monat") or 0) + float(p.get("netz_eur_monat") or 0)
             + float(p.get("mess_eur_monat") or 0)
             + (float(p.get("netz_eur_jahr") or 0) + float(p.get("mess_eur_jahr") or 0)) / 12.0)
    return v * _faktor(p, t or {})


def endpreis_dynamisch(eur_mwh, t, ts=None):
    p = periode(t, ts)
    if p is not None:          # Börsenpreis brutto + Verbrauchspreis brutto
        return eur_mwh / 10.0 * (1 + float(t["mwst_pct"]) / 100.0) + summe_arbeit(p, t)
    return (eur_mwh / 10.0 + float(t["aufschlag_ct"])) * (1 + float(t["mwst_pct"]) / 100.0)


def preis(t, ts, spot_fn, mqtt_fn=None):
    """Arbeitspreis brutto in ct/kWh -> (preis, quelle). quelle: 'boerse', 'fest', 'mqtt', 'ersatz'."""
    if t["art"] == "dynamisch":
        s = spot_fn(ts) if spot_fn else None
        if s is not None:
            return round(endpreis_dynamisch(s, t, ts), 3), "boerse"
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
    return [[s, e, round(endpreis_dynamisch(v, t, s), 2)] for s, e, v in slots if e > von and s < bis]


def grundpreis_tag(t, ts=None):
    p = periode(t, ts)
    if p is not None:
        return grund_monat(p, t) * 12.0 / 365.0
    return float(t["grundpreis_eur_monat"]) * 12.0 / 365.0


def grundpreis_tage(t, tag_keys):
    """Grundpreis über konkrete Tage („JJJJ-MM-TT“) – berücksichtigt Zeiträume mit Stichtag."""
    return sum(grundpreis_tag(t, time.mktime(time.strptime(k + " 12", "%Y-%m-%d %H"))) for k in tag_keys)


def tag_beginn(ts=None):
    lt = time.localtime(ts if ts is not None else time.time())
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
