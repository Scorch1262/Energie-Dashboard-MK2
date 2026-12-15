"""Messstellen, die ihre Werte per MQTT liefern.

- Shelly-Stromsensoren: Wärmepumpe innen, Wärmepumpe außen, Solaranlage inkl. Speicher
- Stromzähler Z1 und Z2 (Messkonzept 8) mit IR-Auslesemodul (z. B. bitShake/Tasmota)
- vorbereitet: Unterzähler der beiden Wohnungen, zwei E-Auto-Ladepunkte, zwei Klimaanlagen
- Rohrtemperaturen an der Wärmepumpe (Vorlauf/Rücklauf WP und Heizung, Zirkulation, Kalt-/Warmwasser)
- Fußbodenheizung (Homematic IP über die HmIP-MQTT-Bridge)
- optional: Strompreis eines Tarifs per MQTT

Vorzeichen: Leistung + = Verbrauch bzw. Bezug. Ausnahme „Solaranlage“: + = Erzeugung.
"""

import copy
import json
import math
import re
import threading
import time

LEISTUNG_MAX_W = 200_000
TEMP_MIN, TEMP_MAX = -40.0, 130.0

# id -> (Standardname, Art, Beschreibung)
MESSSTELLEN = {
    "wp_innen": ("Wärmepumpe innen", "leistung", "Shelly an der Zuleitung der Inneneinheit (mit Heizstab)"),
    "wp_aussen": ("Wärmepumpe außen", "leistung", "Shelly an der Zuleitung der Außeneinheit (Verdichter)"),
    "solar": ("Solaranlage inkl. Speicher", "leistung", "Shelly an der Zuleitung des Wechselrichters · + = Erzeugung"),
    "z1": ("Zähler Z1", "zaehler", "Stromzähler mit IR-Auslesemodul"),
    "z2": ("Zähler Z2", "zaehler", "Stromzähler mit IR-Auslesemodul"),
    "wohnung1": ("Wohnung 1", "unter", "Unterzähler / Shelly der Wohnung"),
    "wohnung2": ("Wohnung 2", "unter", "Unterzähler / Shelly der Wohnung"),
    "ladepunkt1": ("E-Auto Ladepunkt 1", "unter", "Wallbox / Shelly am Ladepunkt"),
    "ladepunkt2": ("E-Auto Ladepunkt 2", "unter", "Wallbox / Shelly am Ladepunkt"),
    "klima1": ("Klimaanlage 1", "unter", "Klimaanlage / Shelly an der Zuleitung"),
    "klima2": ("Klimaanlage 2", "unter", "Klimaanlage / Shelly an der Zuleitung"),
    "waschmaschine1": ("Waschmaschine 1", "unter", "Shelly / Zwischenstecker der Waschmaschine"),
    "waschmaschine2": ("Waschmaschine 2", "unter", "Shelly / Zwischenstecker der Waschmaschine"),
    "trockner1": ("Trockner 1", "unter", "Shelly / Zwischenstecker des Trockners"),
    "trockner2": ("Trockner 2", "unter", "Shelly / Zwischenstecker des Trockners"),
    "ebike1": ("E-Fahrrad 1", "unter", "Shelly / Zwischenstecker am Ladegerät"),
    "ebike2": ("E-Fahrrad 2", "unter", "Shelly / Zwischenstecker am Ladegerät"),
}
# Frei hinzufügbare Messstellen: feste Plätze frei1…frei12, in den Einstellungen per „+ Messstelle“ belegt,
# frei benannt und einem Strang zugewiesen (Hausverteilung, WP-Zähler, in Wohnung 1/2)
ANZAHL_FREI = 12
FREI = tuple(f"frei{i}" for i in range(1, ANZAHL_FREI + 1))
MESSSTELLEN.update({k: (f"Eigene Messstelle {i}", "unter", "frei hinzugefügte Messstelle")
                    for i, k in enumerate(FREI, 1)})
# Temperaturfühler an den Rohren (Anzeige im Reiter Heizung → Anlage)
MESSSTELLEN.update({
    "t_wp_vl": ("Wärmepumpe Vorlauf", "temp", "Rohrfühler Vorlauf von der Außeneinheit"),
    "t_wp_rl": ("Wärmepumpe Rücklauf", "temp", "Rohrfühler Rücklauf zur Außeneinheit"),
    "t_hz_vl": ("Heizung Vorlauf", "temp", "Rohrfühler Vorlauf Heizkreis"),
    "t_hz_rl": ("Heizung Rücklauf", "temp", "Rohrfühler Rücklauf Heizkreis"),
    "t_zirk": ("Zirkulation", "temp", "Rohrfühler Zirkulationsleitung"),
    "t_kw": ("Kaltwasser", "temp", "Rohrfühler Kaltwasserzulauf"),
    "t_ww": ("Warmwasser", "temp", "Rohrfühler Warmwasserabgang"),
})
TEMPERATUREN = tuple(k for k, v in MESSSTELLEN.items() if v[1] == "temp")
UNTER = tuple(k for k, v in MESSSTELLEN.items() if v[1] == "unter")
WOHNUNGEN = ("wohnung1", "wohnung2")
# Messstellen, die einer Gruppe zugeordnet werden können (alles, was Verbrauch misst)
GRUPPIERBAR = ("wp_innen", "wp_aussen") + UNTER
REIHENFOLGE = list(MESSSTELLEN)
ROLLEN = {"netz": "Netzanschluss (gesamt, Zweirichtung)", "wp": "Wärmepumpen-Zweig (Kaskade)",
          "haus": "Haushalts-Zweig", "aus": "nicht für den Energiefluss verwenden"}
ZWEIGE = {"haus": "Haushalt (Tarif Haushalt)", "wp": "am WP-Zähler, parallel zur Wärmepumpe (Tarif Wärmepumpe)"}


def _ms(name, aktiv, topic="", pfad="", faktor=1, **extra):
    d = {"name": name, "aktiv": aktiv, "topic": topic, "json_pfad": pfad, "faktor": faktor}
    d.update(extra)
    return d


DEFAULT_MESSSTELLEN = {
    "wp_innen": _ms("Wärmepumpe innen", True),
    "wp_aussen": _ms("Wärmepumpe außen", True),
    "solar": _ms("Solaranlage inkl. Speicher", True),
    "z1": _ms("Zähler Z1", True, "/Keller/Schaltschrank/Z1/power", rolle="netz",
              bezug_topic="/Keller/Schaltschrank/Z1/e_in", bezug_pfad="",
              einsp_topic="/Keller/Schaltschrank/Z1/e_out", einsp_pfad="", zaehler_faktor=1),
    "z2": _ms("Zähler Z2", True, "/Keller/Schaltschrank/Z2/power", rolle="wp",
              bezug_topic="/Keller/Schaltschrank/Z2/e_in", bezug_pfad="",
              einsp_topic="/Keller/Schaltschrank/Z2/e_out", einsp_pfad="", zaehler_faktor=1),
    "wohnung1": _ms("Wohnung 1", False, zweig="haus"),
    "wohnung2": _ms("Wohnung 2", False, zweig="haus"),
    "ladepunkt1": _ms("E-Auto Ladepunkt 1", False, zweig="haus"),
    "ladepunkt2": _ms("E-Auto Ladepunkt 2", False, zweig="haus"),
    "klima1": _ms("Klimaanlage 1", False, zweig="haus"),
    "klima2": _ms("Klimaanlage 2", False, zweig="haus"),
}
for _id in UNTER:
    if _id not in DEFAULT_MESSSTELLEN:
        DEFAULT_MESSSTELLEN[_id] = _ms(MESSSTELLEN[_id][0], False, zweig="haus")
    if _id not in WOHNUNGEN:
        DEFAULT_MESSSTELLEN[_id]["teil_von"] = ""     # "", "wohnung1", "wohnung2": hängt hinter dem Unterzähler der Wohnung
for _id in GRUPPIERBAR:
    DEFAULT_MESSSTELLEN[_id]["gruppe"] = ""
for _id in TEMPERATUREN:
    DEFAULT_MESSSTELLEN[_id] = _ms(MESSSTELLEN[_id][0], False, offset=0)
DEFAULT_HEIZUNG = {"aktiv": True, "basis_topic": "homematic", "namen": {}, "aus": [], "wohnung": {},
                   # eigene Topics je Fußbodenheizungsregler (z. B. einer je Wohnung); leer = automatische Erkennung
                   "regler": []}
MAX_REGLER = 8
HEIZUNG_WOHNUNGEN = ("wohnung1", "wohnung2")


# --------------------------------------------------------------------------
def _topic_ok(t, wildcard=False):
    if not isinstance(t, str) or len(t) > 200 or "\0" in t:
        return False
    return wildcard or not any(c in t for c in "#+")


def pruefen(lst):
    """Messstellen prüfen und bereinigen. Liefert (bereinigt, fehlerliste)."""
    out = copy.deepcopy(DEFAULT_MESSSTELLEN)
    fehler = []
    if not isinstance(lst, dict):
        return out, (["Messstellen ungültig"] if lst is not None else [])
    for mid, d in lst.items():
        if mid not in out or not isinstance(d, dict):
            continue
        ziel = out[mid]
        name = str(d.get("name", ziel["name"]) or "").strip()[:40]
        ziel["name"] = name or MESSSTELLEN[mid][0]
        ziel["aktiv"] = bool(d.get("aktiv", ziel["aktiv"]))
        for k in ("topic", "bezug_topic", "einsp_topic"):
            if k in ziel:
                t = str(d.get(k, ziel[k]) or "").strip()
                if not _topic_ok(t):
                    fehler.append(f"{ziel['name']}: Topic darf kein # oder + enthalten")
                    t = ""
                ziel[k] = t
        for k in ("json_pfad", "bezug_pfad", "einsp_pfad"):
            if k in ziel:
                ziel[k] = str(d.get(k, ziel[k]) or "").strip()[:100]
        for k in ("faktor", "zaehler_faktor"):
            if k in ziel:
                try:
                    f = float(d.get(k, ziel[k]))
                    if f == 0 or not -100000 <= f <= 100000 or not math.isfinite(f):
                        raise ValueError
                except (TypeError, ValueError):
                    fehler.append(f"{ziel['name']}: Faktor ungültig (nicht 0)")
                    f = 1
                ziel[k] = int(f) if f == int(f) else f
        if "rolle" in ziel:
            r = d.get("rolle", ziel["rolle"])
            ziel["rolle"] = r if r in ROLLEN else ziel["rolle"]
        if "zweig" in ziel:
            z = d.get("zweig", ziel["zweig"])
            ziel["zweig"] = z if z in ZWEIGE else "haus"
        if "teil_von" in ziel:
            t = d.get("teil_von", "")
            ziel["teil_von"] = t if t in WOHNUNGEN + ("haushalt",) else ""
        if "gruppe" in ziel:
            ziel["gruppe"] = " ".join(str(d.get("gruppe", "") or "").split())[:30]
        if "offset" in ziel:
            try:
                o = float(d.get("offset", ziel["offset"]) or 0)
                if not -20 <= o <= 20 or not math.isfinite(o):
                    raise ValueError
            except (TypeError, ValueError):
                fehler.append(f"{ziel['name']}: Korrektur muss zwischen -20 und 20 K liegen")
                o = 0
            ziel["offset"] = int(o) if o == int(o) else o
    rollen = [out[z]["rolle"] for z in ("z1", "z2") if out[z]["aktiv"] and out[z]["rolle"] != "aus"]
    if len(rollen) != len(set(rollen)):
        fehler.append("Zähler Z1 und Z2 dürfen nicht dieselbe Rolle haben")
        out["z2"]["rolle"] = "aus" if out["z1"]["rolle"] == out["z2"]["rolle"] else out["z2"]["rolle"]
    return out, fehler


def effektiver_zweig(ms, mid):
    """Zweig (Tarif) einer Unter-Messstelle: hängt sie in einer aktiven Wohnung, gilt deren Zweig;
    im Allgemeinstrom (Rest des Haushalts) immer der Haushaltsvertrag."""
    p = eltern(ms, mid)
    if p == "haushalt":
        return "haus"
    return ms[p].get("zweig", "haus") if p else (ms.get(mid) or {}).get("zweig", "haus")


def eltern(ms, mid):
    """Wohnung (nur wenn aktiv) bzw. „haushalt“ (Allgemeinstrom), in der die Messstelle hängt, sonst ""."""
    p = (ms.get(mid) or {}).get("teil_von") or ""
    if p == "haushalt":
        return p
    return p if p and (ms.get(p) or {}).get("aktiv") else ""


def gruppe_von(ms, senke):
    """Gruppe einer Senke aus dem Energiefluss ("" = keine). „wp“ (Ersatzwert) erbt die Gruppe von WP innen."""
    if senke == "wp":
        senke = "wp_innen"
    return ((ms.get(senke) or {}).get("gruppe") or "").strip()


def heizung_pruefen(h):
    out = copy.deepcopy(DEFAULT_HEIZUNG)
    fehler = []
    if not isinstance(h, dict):
        return out, fehler
    out["aktiv"] = bool(h.get("aktiv", True))
    t = str(h.get("basis_topic", out["basis_topic"]) or "").strip().strip("/")
    if not _topic_ok(t):
        fehler.append("Heizung: Basis-Topic darf kein # oder + enthalten")
        t = DEFAULT_HEIZUNG["basis_topic"]
    out["basis_topic"] = t
    namen = h.get("namen") if isinstance(h.get("namen"), dict) else {}
    out["namen"] = {str(k)[:200]: str(v).strip()[:40] for k, v in list(namen.items())[:200] if str(v).strip()}
    aus = h.get("aus") if isinstance(h.get("aus"), list) else []
    out["aus"] = sorted({str(t)[:200] for t in aus[:100] if isinstance(t, str) and t})
    wo = h.get("wohnung") if isinstance(h.get("wohnung"), dict) else {}
    out["wohnung"] = {str(k)[:200]: v for k, v in list(wo.items())[:100] if v in HEIZUNG_WOHNUNGEN}
    reg = h.get("regler") if isinstance(h.get("regler"), list) else []
    out["regler"], gesehen = [], set()
    for r in reg[:MAX_REGLER]:
        if not isinstance(r, dict):
            continue
        rt = regler_topic(r.get("topic"))
        if not rt:
            continue
        if not _topic_ok(rt):
            fehler.append(f"Heizung: Topic „{rt}“ darf kein # oder + enthalten")
            continue
        if rt in gesehen:
            fehler.append(f"Heizung: Topic „{rt}“ ist doppelt eingetragen")
            continue
        gesehen.add(rt)
        out["regler"].append({"name": " ".join(str(r.get("name") or "").split())[:40], "topic": rt,
                              "wohnung": r.get("wohnung") if r.get("wohnung") in HEIZUNG_WOHNUNGEN else ""})
    return out, fehler


def regler_topic(t):
    """Topic eines Reglers vereinheitlichen: ohne führenden/abschließenden „/“ und ohne „/json“."""
    t = str(t or "").strip().strip("/")
    return t[:-5] if t.endswith("/json") else t


def regler_namen_wohnung(h):
    """Namen und Wohnungszuordnung aus der Heizungs-Konfiguration – eigene Regler-Topics haben Vorrang."""
    namen, wohnung = dict(h.get("namen") or {}), dict(h.get("wohnung") or {})
    for r in h.get("regler") or []:
        if r.get("name"):
            namen[r["topic"]] = r["name"]
        if r.get("wohnung"):
            wohnung[r["topic"]] = r["wohnung"]
    return namen, wohnung


# --------------------------------------------------------------------------
def zahl_lesen(payload, pfad=""):
    """MQTT-Nachricht -> Zahl. pfad z. B. "apower" oder "ENERGY.Power"; leer = reine Zahl.
    Wirft ValueError bei unbrauchbaren Daten."""
    text = payload.decode("utf-8", "replace").strip() if isinstance(payload, (bytes, bytearray)) else str(payload)
    if pfad:
        obj = json.loads(text)
        for teil in pfad.split("."):
            if isinstance(obj, list):
                obj = obj[int(teil)]
            elif isinstance(obj, dict):
                if teil not in obj:
                    raise ValueError(f"Feld „{teil}“ fehlt in der Nachricht")
                obj = obj[teil]
            else:
                raise ValueError(f"Feld „{teil}“ nicht gefunden")
        val = obj
    else:
        val = text
        if text.startswith("{"):
            raise ValueError("Nachricht ist JSON – bitte das JSON-Feld angeben")
    if isinstance(val, bool) or val is None:
        raise ValueError("Wert ist kein Zahlenwert")
    v = float(val)
    if not math.isfinite(v):
        raise ValueError("Wert ist keine endliche Zahl")
    return v


# --------------------------------------------------------------------------
class Heizung:
    """Fußbodenheizungsaktoren aus der HmIP-MQTT-Bridge (…/json oder einzelne …/ventil-Topics)."""

    RE_VENTIL = re.compile(r"^(?:(?P<zone>.+)/)?ventil(?:_(?P<kanal>\d+))?$")

    def __init__(self):
        self.lock = threading.Lock()
        self.geraete = {}       # Geräte-Topic -> {...}

    def reset(self):
        with self.lock:
            self.geraete = {}

    @staticmethod
    def _zone_schluessel(key):
        """'bad/ventil' -> ('bad', 'ventil'), 'ventil_status_3' -> ('kanal-3', 'ventil_status')."""
        for feld in ("ventiltemperatur", "ventil_status", "ventil"):
            if key == feld:
                return "", feld
            if key.endswith("/" + feld):
                return key[: -len(feld) - 1], feld
            m = re.match(rf"^{feld}_(\d+)$", key)
            if m:
                return f"kanal-{m.group(1)}", feld
        return None, None

    def _geraet(self, topic):
        g = self.geraete.get(topic)
        if g is None:
            if len(self.geraete) >= 60:
                return None
            g = self.geraete[topic] = {"topic": topic, "name": topic.rsplit("/", 1)[-1], "raum": "", "modell": "",
                                       "verfuegbar": True, "zeit": 0, "zonen": {}}
        return g

    def nachricht(self, basis, topic, payload, zwingen=False):
        """basis "" erlaubt (Regler-Topic ohne Elternebene); zwingen = eigenes Regler-Topic, auch ohne Ventilwerte anlegen."""
        if basis and not topic.startswith(basis + "/"):
            return
        rest = topic[len(basis) + 1:] if basis else topic
        text = payload.decode("utf-8", "replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
        now = time.time()
        if rest.endswith("/json"):
            try:
                obj = json.loads(text)
            except ValueError:
                return
            if not isinstance(obj, dict):
                return
            zonen = {}
            for k, v in obj.items():
                z, feld = self._zone_schluessel(k)
                if feld is None:
                    continue
                zonen.setdefault(z, {})[feld] = v
            if not zwingen and not any("ventil" in z for z in zonen.values()):
                return                          # kein Ventil -> keine Fußbodenheizung
            with self.lock:
                g = self._geraet(topic[:-5])
                if g is None:
                    return
                g.update(name=str(obj.get("name") or g["name"])[:60], raum=str(obj.get("raum") or "")[:60],
                         modell=str(obj.get("modell") or "")[:40], verfuegbar=obj.get("verfuegbar", True) is not False,
                         zeit=now, zonen=zonen)
            return
        # einzelne Topics: <geraet>/<zone>/ventil, <geraet>/ventil_3, …/ventil_status, …/ventiltemperatur
        teile = rest.split("/")
        letzter = teile[-1]
        feld = None
        for f in ("ventiltemperatur", "ventil_status", "ventil"):
            if letzter == f or re.match(rf"^{f}_\d+$", letzter):
                feld = f
                break
        if feld is None:
            if letzter in ("name", "verfuegbar") and len(teile) >= 2:
                with self.lock:
                    g = self.geraete.get(topic.rsplit("/", 1)[0])
                    if g is not None:
                        if letzter == "name":
                            g["name"] = text[:60]
                        else:
                            g["verfuegbar"] = text.strip().lower() not in ("offline", "false", "0")
            return
        m = re.match(rf"^{feld}_(\d+)$", letzter)
        if m:
            zone, geraet = f"kanal-{m.group(1)}", "/".join(([basis] if basis else []) + teile[:-1])
        elif len(teile) >= 3:
            zone, geraet = teile[-2], "/".join(([basis] if basis else []) + teile[:-2])
        else:
            zone, geraet = "", "/".join(([basis] if basis else []) + teile[:-1])
        try:
            val = float(text) if feld != "ventil_status" else text[:40]
        except ValueError:
            return
        with self.lock:
            g = self.geraete.get(geraet)
            if g is None and feld != "ventil":
                return
            g = g or self._geraet(geraet)
            if g is None:
                return
            g["zonen"].setdefault(zone, {})[feld] = val
            g["zeit"] = now

    def snapshot(self, namen=None, aus=None, wohnung=None):
        """Alle erkannten Aktoren. namen: {geraete_topic: Name, "topic|zone": Name}; aus: ausgeblendete Aktoren;
        wohnung: {geraete_topic: "wohnung1"|"wohnung2"} (je Wohnung ein Fußbodenheizungsregler)."""
        namen = namen or {}
        wohnung = wohnung or {}
        aus = set(aus or [])
        out = []
        with self.lock:
            geraete = copy.deepcopy(list(self.geraete.values()))
        for g in sorted(geraete, key=lambda x: (x["raum"], x["name"], x["topic"])):
            zonen = []
            for z, d in sorted(g["zonen"].items(), key=lambda kv: _kanal_sort(kv[0])):
                if "ventil" not in d:
                    continue
                key = g["topic"] + "|" + z
                auto = _schoen(z) if z else g["name"]
                v = d.get("ventil")
                zonen.append({"key": key, "name": namen.get(key) or auto, "auto": auto,
                              "ventil": float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None,
                              "status": d.get("ventil_status"),
                              "temp": d.get("ventiltemperatur") if isinstance(d.get("ventiltemperatur"), (int, float)) else None})
            werte = [z["ventil"] for z in zonen if z["ventil"] is not None]
            out.append({"topic": g["topic"], "name": namen.get(g["topic"]) or g["name"], "name_auto": g["name"],
                        "ausgeblendet": g["topic"] in aus, "wohnung": wohnung.get(g["topic"], ""), "raum": g["raum"], "modell": g["modell"],
                        "verfuegbar": g["verfuegbar"], "zeit": g["zeit"], "zonen": zonen,
                        "mittel": round(sum(werte) / len(werte), 1) if werte else None,
                        "offen": sum(1 for w in werte if w > 0)})
        return out


def _kanal_sort(z):
    m = re.match(r"^kanal-(\d+)$", z or "")
    return (0, int(m.group(1)), "") if m else (1, 0, z or "")


def _schoen(slug):
    m = re.match(r"^kanal-(\d+)$", slug)
    if m:
        return f"Kanal {m.group(1)}"
    t = slug.replace("-", " ").replace("_", " ").strip()
    return t[:1].upper() + t[1:] if t else slug


# --------------------------------------------------------------------------
class Messwerte:
    """Letzte Werte aller Messstellen (aus MQTT)."""

    def __init__(self, cfg_getter):
        self.diagramme = None        # eigene MQTT-Diagramme (energie.diagramme), wird vom Dienst gesetzt
        self.reiter = None           # Reiter „Diagramme“ (energie.reiter), wird vom Dienst gesetzt
        self.cfg_getter = cfg_getter          # -> Abschnitt "energie"
        self.lock = threading.Lock()
        self.werte = {}                        # schluessel -> {"v", "zeit", "fehler", "roh"}
        self.heizung = Heizung()
        self.empfangen = 0

    def reset(self):
        with self.lock:
            self.werte = {}

    def _abos(self):
        """(topic, schluessel, pfad, faktor) aller aktiven Messstellen und Preis-Topics."""
        c = self.cfg_getter()
        out = []
        for mid, m in c["messstellen"].items():
            if not m["aktiv"]:
                continue
            if m.get("topic"):
                out.append((m["topic"], mid, m["json_pfad"], m["faktor"], m.get("offset")))
            if m.get("bezug_topic"):
                out.append((m["bezug_topic"], mid + ":bezug", m.get("bezug_pfad", ""), m.get("zaehler_faktor", 1), None))
            if m.get("einsp_topic"):
                out.append((m["einsp_topic"], mid + ":einsp", m.get("einsp_pfad", ""), m.get("zaehler_faktor", 1), None))
        for tid, t in c["tarife"].items():
            if isinstance(t, dict) and t.get("art") == "mqtt" and t.get("mqtt_topic"):
                out.append((t["mqtt_topic"], "preis:" + tid, t.get("mqtt_pfad", ""), t.get("mqtt_faktor", 1), None))
        return out

    def topics(self):
        c = self.cfg_getter()
        t = sorted({a[0] for a in self._abos()} | set(self.diagramme.topics() if self.diagramme else [])
                   | set(self.reiter.topics() if self.reiter else []))
        h = c["heizung"]
        if h["aktiv"] and h.get("regler"):
            for r in h["regler"]:                       # eigene Topics je Regler
                t += [r["topic"], r["topic"] + "/#"]
        elif h["aktiv"] and h["basis_topic"]:
            t.append(h["basis_topic"] + "/#")
        return t

    def on_message(self, topic, payload):
        now = time.time()
        self.empfangen += 1
        c = self.cfg_getter()
        h = c["heizung"]
        if h["aktiv"] and h.get("regler"):
            for r in h["regler"]:
                rt = r["topic"]
                if topic == rt or topic.startswith(rt + "/"):
                    eltern = rt.rsplit("/", 1)[0] if "/" in rt else ""
                    # JSON direkt auf dem Regler-Topic wie …/json behandeln
                    t2 = rt + "/json" if topic == rt else topic
                    self.heizung.nachricht(eltern, t2, payload, zwingen=True)
                    break
        elif h["aktiv"] and h["basis_topic"] and topic.startswith(h["basis_topic"] + "/"):
            self.heizung.nachricht(h["basis_topic"], topic, payload)
        if self.diagramme:
            self.diagramme.nachricht(topic, payload, now)
        if self.reiter:
            self.reiter.nachricht(topic, payload, now)
        for t, key, pfad, faktor, offset in self._abos():
            if t != topic:
                continue
            roh = payload.decode("utf-8", "replace")[:120] if isinstance(payload, (bytes, bytearray)) else str(payload)[:120]
            try:
                v = zahl_lesen(payload, pfad) * float(faktor)
                if offset is not None:          # Temperaturfühler: Korrektur in K, Plausibilität in °C
                    v += float(offset)
                    if not TEMP_MIN <= v <= TEMP_MAX:
                        raise ValueError(f"unplausible Temperatur {v:g} °C")
                elif ":" not in key and abs(v) > LEISTUNG_MAX_W:
                    raise ValueError(f"unplausibler Wert {v:g} W")
                if key.endswith(":bezug") or key.endswith(":einsp"):
                    if v < 0:
                        raise ValueError("Zählerstand negativ")
                with self.lock:
                    self.werte[key] = {"v": v, "zeit": now, "fehler": "", "roh": roh}
            except (ValueError, TypeError, IndexError) as e:
                with self.lock:
                    alt = self.werte.get(key, {})
                    # unbrauchbarer Wert setzt den Zeitstempel NICHT neu -> Messstelle veraltet
                    self.werte[key] = {"v": alt.get("v"), "zeit": alt.get("zeit", 0), "fehler": str(e)[:120], "roh": roh}

    def wert(self, key, max_alter):
        """Aktueller Wert oder None (fehlt / zu alt)."""
        with self.lock:
            w = self.werte.get(key)
        if not w or w["v"] is None or time.time() - w["zeit"] > max_alter:
            return None
        return w["v"]

    def roh(self, key):
        with self.lock:
            w = self.werte.get(key)
            return dict(w) if w else None

    def snapshot(self):
        with self.lock:
            return {k: dict(v) for k, v in self.werte.items()}
