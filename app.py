#!/usr/bin/env python3
"""Energie-Dashboard-MK2

Ein Programm für die ganze Haus-Energie:
- Solaranlage: Huawei SUN2000 mit LUNA2000-Speicher direkt per Modbus TCP
  (alle Funktionen und Sicherheitsfunktionen des Huawei-Solar-Dashboard-MK1, Seite /solar/)
- Wärmepumpe: Bosch über die K 40 RF Local API des Connect-Key, nur lesend
  (alle Funktionen des Bosch-WP-Dashboard-MK1, Seite /wp/)
- Messstellen per MQTT: Shelly an Wärmepumpe innen/außen und Solaranlage, Zähler Z1/Z2
  (Messkonzept 8), vorbereitet für Wohnungen und E-Auto-Ladepunkte, Fußbodenheizung (HmIP)
- Gesamtübersicht (Seite /): Energiefluss – woher kommt der Strom, wohin fließt er –,
  Verbrauch je Bereich, zwei dynamische Stromverträge mit eigenen Namen, Kosten, Heizung

Nur Python-Standardbibliothek – läuft als exe (PyInstaller), unter Linux,
auf dem Raspberry Pi oder auf OpenWrt-Routern mit python3.
"""

import copy
import json
import os
import queue
import socket
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from energie import messstellen as MS
from energie import diagramme as DG
from energie import reiter as RD
from energie import tarife as TF
from energie.bilanz import summieren
from energie.dienst import EnergieDienst
from energie.icons import ICONS
from energie.suche import topics_suchen
from energie.webui import BEREICHE_NAV, EINBETTEN, PAGE
from solar import app_solar
from solar.mqtt import test_broker
from wp import app_wp

APP_NAME = "Energie-Dashboard-MK2"
APP_VERSION = "2.1.0"
CONFIG_VERSION = 1


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE = base_dir()
DATA_DIR = os.path.join(BASE, "daten")
CONFIG_PATH = os.path.join(BASE, "config.json")
LOGFILE_PATH = os.path.join(DATA_DIR, "protokoll.log")

DEFAULT_ENERGIE = {
    "mqtt": {"senden": True, "basis_topic": "energie", "retain": True, "nur_aenderungen": False,
             "erzwingen_s": 60, "json_topic": False, "intervall_s": 10, "ausgeschlossen": []},
    "max_alter_s": 60,
    "netz_quelle": "huawei",
    # Anlagenschema: Unterzähler hinter dem Haushalt + virtueller Zähler für den Rest (Allgemeinstrom)
    "schema": {"unter_hinter_haushalt": False, "rest_name": "Allgemeinstrom"},
    "diagramme": [],                # eigene MQTT-Diagramme für die Reiter Solar und Heizung
    "reiter": copy.deepcopy(RD.DEFAULT_REITER),   # Reiter „Diagramme“ (Format MQTT-Dashboard-MK4)
    "messstellen": copy.deepcopy(MS.DEFAULT_MESSSTELLEN),
    "heizung": copy.deepcopy(MS.DEFAULT_HEIZUNG),
    "tarife": copy.deepcopy(TF.DEFAULT_TARIFE),
}
DEFAULT_CONFIG = {
    "web": {"port": 8100, "titel": "Energie"},
    "mqtt": {"aktiv": False, "host": "", "port": 1883, "benutzer": "", "passwort": "",
             "client_id": "energie-dashboard"},
    "system": {"standby_verhindern": True},
    "energie": DEFAULT_ENERGIE,
    "waermepumpe": copy.deepcopy(app_wp.DEFAULT_ABSCHNITT),
    "solar": copy.deepcopy(app_solar.DEFAULT_ABSCHNITT),
    "config_version": CONFIG_VERSION,
}
RULES = {
    ("web", "port"): (int, 1, 65535), ("web", "titel"): (str, 0, 60),
    ("mqtt", "aktiv"): (bool, 0, 0), ("mqtt", "host"): (str, 0, 255), ("mqtt", "port"): (int, 1, 65535),
    ("mqtt", "benutzer"): (str, 0, 255), ("mqtt", "passwort"): (str, 0, 255), ("mqtt", "client_id"): (str, 1, 48),
    ("system", "standby_verhindern"): (bool, 0, 0),
}
ENERGIE_MQTT_RULES = {
    "senden": (bool, 0, 0), "basis_topic": (str, 1, 128), "retain": (bool, 0, 0), "nur_aenderungen": (bool, 0, 0),
    "erzwingen_s": (float, 0, 86400), "json_topic": (bool, 0, 0), "intervall_s": (float, 2, 3600),
}
LABELS = {"web": "Webseite", "mqtt": "MQTT-Broker", "system": "System"}
FELDNAMEN = {"port": "Port", "titel": "Titel", "host": "Broker", "benutzer": "Benutzer", "passwort": "Passwort",
             "client_id": "Client-ID", "basis_topic": "Basis-Topic", "erzwingen_s": "Senden erzwingen nach",
             "intervall_s": "Sendeintervall", "standby_verhindern": "Standby verhindern"}

# --------------------------------------------------------------------------
# Protokoll (blockiert nie: Konsole und Datei schreibt ein eigener Thread –
# unter Windows hält eine Markierung im Konsolenfenster sonst das ganze Programm an)
# --------------------------------------------------------------------------
LOG = deque(maxlen=1000)
_log_lock = threading.Lock()
_log_queue = queue.Queue(maxsize=5000)


def log(msg):
    line = time.strftime("%d.%m.%Y %H:%M:%S") + "  " + msg
    with _log_lock:
        LOG.append(line)
    try:
        _log_queue.put_nowait(line)
    except queue.Full:
        pass


def _log_writer():
    while True:
        line = _log_queue.get()
        try:
            print(line, flush=True)
        except Exception:  # noqa: BLE001  (z. B. Konsole ohne UTF-8 oder geschlossen)
            pass
        try:
            if os.path.exists(LOGFILE_PATH) and os.path.getsize(LOGFILE_PATH) > 2_000_000:
                os.replace(LOGFILE_PATH, LOGFILE_PATH + ".1")
            with open(LOGFILE_PATH, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass


# --------------------------------------------------------------------------
# Konfiguration (eine config.json für alles)
# --------------------------------------------------------------------------
_cfg_lock = threading.RLock()
_file_lock = threading.Lock()
CONFIG = copy.deepcopy(DEFAULT_CONFIG)


def get_config():
    with _cfg_lock:
        return CONFIG


def get_energie():
    with _cfg_lock:
        return CONFIG["energie"]


def save_config():
    with _cfg_lock:
        data = copy.deepcopy(CONFIG)
    with _file_lock:
        tmp = CONFIG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, CONFIG_PATH)


def set_config(new):
    global CONFIG
    with _cfg_lock:
        CONFIG = new
    save_config()


def _feld(val, typ, lo, hi):
    if typ is bool:
        if not isinstance(val, bool):
            raise ValueError
        return val
    if typ is int:
        if isinstance(val, bool) or val is None or float(val) != int(float(val)):
            raise ValueError
        val = int(float(val))
    elif typ is float:
        if isinstance(val, bool) or val is None:
            raise ValueError
        val = float(val)
        if val == int(val):
            val = int(val)
    else:
        if not isinstance(val, str):
            raise ValueError
        val = val.strip()
        if not lo <= len(val) <= hi:
            raise ValueError
        return val
    if not lo <= val <= hi:
        raise ValueError
    return val


def validate(cfg):
    """Prüft die gemeinsamen Einstellungen und den Abschnitt „energie“.
    Die Abschnitte „solar“ und „waermepumpe“ prüfen die Bereiche selbst."""
    out = copy.deepcopy(cfg)
    errors = []
    for sec in ("web", "mqtt", "system"):
        if not isinstance(out.get(sec), dict):
            out[sec] = copy.deepcopy(DEFAULT_CONFIG[sec])
    for (sec, key), (typ, lo, hi) in RULES.items():
        try:
            out[sec][key] = _feld(out[sec].get(key), typ, lo, hi)
        except (ValueError, TypeError):
            bereich = f" (erlaubt {lo}–{hi})" if typ in (int, float) else ""
            errors.append(f"{LABELS[sec]} → {FELDNAMEN.get(key, key)} ungültig{bereich}")
            out[sec][key] = DEFAULT_CONFIG[sec][key]
    e = out.get("energie") if isinstance(out.get("energie"), dict) else {}
    en = copy.deepcopy(DEFAULT_ENERGIE)
    em = e.get("mqtt") if isinstance(e.get("mqtt"), dict) else {}
    for key, (typ, lo, hi) in ENERGIE_MQTT_RULES.items():
        if key not in em:
            continue
        try:
            en["mqtt"][key] = _feld(em[key], typ, lo, hi)
        except (ValueError, TypeError):
            bereich = f" (erlaubt {lo}–{hi})" if typ in (int, float) else ""
            errors.append(f"Energie-MQTT → {FELDNAMEN.get(key, key)} ungültig{bereich}")
    t = en["mqtt"]["basis_topic"].strip("/")
    if not t or any(c in t for c in "#+"):
        errors.append("Energie-MQTT → Basis-Topic darf weder leer sein noch # oder + enthalten")
        t = DEFAULT_ENERGIE["mqtt"]["basis_topic"]
    en["mqtt"]["basis_topic"] = t
    aus = app_solar.clean_excluded(em.get("ausgeschlossen"))
    if aus is None:
        errors.append("Energie-MQTT → Auswahl der Werte ungültig")
        aus = []
    en["mqtt"]["ausgeschlossen"] = aus
    if "max_alter_s" in e:
        try:
            en["max_alter_s"] = _feld(e["max_alter_s"], float, 5, 3600)
        except (ValueError, TypeError):
            errors.append("Messstellen → max. Alter ungültig (erlaubt 5–3600 s)")
    if e.get("netz_quelle") not in (None, "huawei", "z1"):
        errors.append("Messstellen → Quelle der Netzleistung ungültig")
    en["netz_quelle"] = e.get("netz_quelle") if e.get("netz_quelle") in ("huawei", "z1") else "huawei"
    en["diagramme"], f_d = DG.pruefen(e.get("diagramme"))
    errors += f_d
    en["reiter"], f_r = RD.pruefen(e.get("reiter"))
    errors += f_r
    sc = e.get("schema") if isinstance(e.get("schema"), dict) else {}
    rest = " ".join(str(sc.get("rest_name") or "").split())[:30] or "Allgemeinstrom"
    en["schema"] = {"unter_hinter_haushalt": bool(sc.get("unter_hinter_haushalt", False)), "rest_name": rest}
    en["messstellen"], f1 = MS.pruefen(e.get("messstellen"))
    en["heizung"], f2 = MS.heizung_pruefen(e.get("heizung"))
    en["tarife"], f3 = TF.pruefen(e.get("tarife"))
    errors += f1 + f2 + f3
    out["energie"] = en
    for sec in ("waermepumpe", "solar"):
        if not isinstance(out.get(sec), dict):
            out[sec] = copy.deepcopy(DEFAULT_CONFIG[sec])
    out["config_version"] = CONFIG_VERSION
    return (not errors), "; ".join(errors), out


def merge(dst, src):
    if not isinstance(src, dict):
        return
    for k, v in src.items():
        if k in ("waermepumpe", "solar") and isinstance(v, dict):
            dst[k] = copy.deepcopy(v)               # prüfen die Bereiche selbst
        elif k in dst and isinstance(dst[k], dict) and isinstance(v, dict):
            merge(dst[k], v)
        elif k in dst:
            dst[k] = v


def load_config():
    global CONFIG
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                roh = json.load(f)
            merge(cfg, roh)
            # Messstellen/Tarife vollständig aus der Datei übernehmen (nicht mit Standard mischen)
            for k in ("messstellen", "tarife", "heizung"):
                if isinstance((roh.get("energie") or {}).get(k), dict):
                    cfg["energie"][k] = roh["energie"][k]
        except (OSError, ValueError, AttributeError) as e:
            log(f"config.json fehlerhaft ({e}) – verwende Standardwerte")
    ok, err, cleaned = validate(cfg)
    if not ok:
        log(f"config.json: {err} – betroffene Werte auf Standard gesetzt")
    with _cfg_lock:
        CONFIG = cleaned
    save_config()


# --------------------------------------------------------------------------
# Verbindung zu den Bereichen
# --------------------------------------------------------------------------
class Host:
    """Was die Bereiche (Solar, Wärmepumpe) vom Hauptprogramm brauchen."""
    version = APP_VERSION
    config_path = CONFIG_PATH

    @staticmethod
    def log(msg):
        log(msg)

    @staticmethod
    def daten_dir(name):
        p = os.path.join(DATA_DIR, name)
        os.makedirs(p, exist_ok=True)
        return p

    @staticmethod
    def master():
        return get_config()

    @staticmethod
    def abschnitt_speichern(name, fn):
        global CONFIG
        with _cfg_lock:
            new = copy.deepcopy(CONFIG)
            new[name] = fn(new)
            CONFIG = new
        save_config()

    @staticmethod
    def bereiche_nav(aktiv):
        return BEREICHE_NAV.replace(f'data-b="{aktiv}"', f'data-b="{aktiv}" class="on"')

    @staticmethod
    def einbetten():
        return EINBETTEN

    @staticmethod
    def broker_text():
        m = get_config()["mqtt"]
        if not m["host"]:
            return "kein Broker eingestellt"
        return f"{m['host']}:{m['port']}" + ("" if m["aktiv"] else " (MQTT aus)")

    @staticmethod
    def anbieter_laedt_speicher():
        t = get_energie()["tarife"]["haus"]
        return t["name"] if t["laedt_speicher"] else ""

    @staticmethod
    def diagramme_ui(bereich):
        """Baustein mit den eigenen MQTT-Diagrammen für die Seiten Solar / Wärmepumpe."""
        from energie.diagramme_ui import snippet
        return snippet(bereich)

    @staticmethod
    def rohr_temperaturen():
        """Rohrtemperaturen (MQTT-Messstellen) für das Anlagenbild der Wärmepumpe."""
        e = get_energie()
        out = {}
        for mid in MS.TEMPERATUREN:
            m = e["messstellen"][mid]
            if not (m["aktiv"] and m["topic"]):
                continue
            w = dienst.messwerte.roh(mid) if dienst else None
            alter = time.time() - w["zeit"] if w and w.get("zeit") else None
            frisch = bool(w and w["v"] is not None and alter is not None and alter <= max(e["max_alter_s"], 300))
            out[mid] = {"name": m["name"], "v": round(w["v"], 2) if frisch else None,
                        "alter": None if alter is None else round(alter), "fehler": (w or {}).get("fehler", "")}
        return out

    @staticmethod
    def wp_messstellen():
        ms = get_energie()["messstellen"]
        return [{"name": ms[m]["name"], "topic": ms[m]["topic"], "json_pfad": ms[m]["json_pfad"],
                 "faktor": ms[m]["faktor"]} for m in ("wp_innen", "wp_aussen") if ms[m]["topic"]]


class Quellen:
    """Liefert dem Energie-Dienst die direkt abgefragten Werte."""

    @staticmethod
    def solar():
        if app_solar.poller is None:
            return None
        vals, static, st = app_solar.poller.snapshot()
        return vals, static, st, float(app_solar.get_config()["wechselrichter"]["intervall_s"])

    @staticmethod
    def wp():
        ab = app_wp.abfrage
        if ab is None:
            return None
        with ab.lock:
            w = ab.werte.get("calc:el_leistung")
            el = w["v"] if w and isinstance(w.get("v"), (int, float)) else None
        st = ab.status
        return {"verbunden": bool(st.get("verbunden")), "letzte_abfrage": st.get("letzte_abfrage") or 0,
                "intervall": float(app_wp.get_config()["gateway"]["intervall_s"]), "el_leistung": el}

    @staticmethod
    def spot_slots():
        sm = app_solar.smart
        if sm is None:
            return []
        with sm.lock:
            return list(sm.prices)

    @staticmethod
    def spot(ts):
        for s, e, v in Quellen.spot_slots():
            if s <= ts < e:
                return v
        return None


dienst = None

# --------------------------------------------------------------------------
# Windows: Konsole, Standby, Beenden
# --------------------------------------------------------------------------


def set_standby_block(on):
    if os.name != "nt":
        return
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0)
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint32(flags))
        if on:
            log("Windows: Standby wird verhindert, solange das Programm läuft")
    except Exception as e:  # noqa: BLE001
        log(f"Standby-Einstellung: {e}")


def windows_setup():
    """QuickEdit der Konsole aus (Mausklick ins Fenster würde das Programm anhalten),
    Standby optional verhindern, beim Schließen eigene Netzladung/Entladung beenden."""
    if os.name != "nt":
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.GetStdHandle(-10)                       # STD_INPUT_HANDLE
        mode = ctypes.c_uint32()
        if k32.GetConsoleMode(h, ctypes.byref(mode)):
            k32.SetConsoleMode(h, (mode.value & ~0x0040) | 0x0080)
            log("Windows: Schnellbearbeitung der Konsole deaktiviert (verhindert Anhalten durch Mausklick)")
    except Exception as e:  # noqa: BLE001
        log(f"Windows-Konsole: {e}")
    set_standby_block(get_config()["system"]["standby_verhindern"])
    try:
        import ctypes
        from ctypes import wintypes

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
        def _on_close(event):
            # 2 = Fenster geschlossen, 5 = Abmelden, 6 = Herunterfahren
            if event in (0, 1, 2, 5, 6):
                log("Programm wird beendet – laufende Netzladung/Entladung wird gestoppt")
                app_solar.notstopp()
                try:
                    if dienst is not None:
                        dienst.speichern()
                    if app_wp.abfrage is not None:
                        app_wp.abfrage.energie.speichern()
                except Exception:  # noqa: BLE001
                    pass
            return False
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_on_close, True)
        globals()["_close_handler"] = _on_close          # Referenz halten
    except Exception as e:  # noqa: BLE001
        log(f"Windows-Beenden-Handler: {e}")


# --------------------------------------------------------------------------
# Daten für die Webseite
# --------------------------------------------------------------------------
KERN_WP = ("aussen", "vorlauf", "vorlauf_soll", "ruecklauf", "ww", "ww_soll", "ww_status", "heizstab_status",
           "verdichter_w", "heizstab_w", "modulation", "status", "anforderung", "hk_raum", "hk_raum_soll",
           "hk_status", "druck", "meldungen")
CALC_WP = ("calc:el_leistung", "calc:th_leistung", "calc:cop_aktuell", "calc:betrieb", "calc:spreizung",
           "calc:waerme_heute", "calc:strom_heute", "calc:cop_heute", "calc:cop_gestern", "calc:jaz")


def wp_info():
    ab = app_wp.abfrage
    if ab is None:
        return None
    k = ab.kern
    out = {key: {"v": k[key]["v"], "t": k[key]["t"], "u": k[key]["u"]} for key in KERN_WP if key in k}
    with ab.lock:
        for cid in CALC_WP:
            w = ab.werte.get(cid)
            if w:
                out[cid[5:]] = {"v": w["v"], "t": w["t"], "u": ""}
    return out


def mqtt_status():
    m = get_config()["mqtt"]
    st = dict(dienst.mqtt.state) if dienst else {"verbunden": False, "fehler": ""}
    st["aktiv"] = m["aktiv"]
    st["broker"] = Host.broker_text()
    return st


def messstellen_status():
    e = get_energie()
    alter = float(e["max_alter_s"])
    snap = dienst.messwerte.snapshot() if dienst else {}
    jetzt = time.time()
    out = {}
    for mid, m in e["messstellen"].items():
        keys = [mid] + ([mid + ":bezug", mid + ":einsp"] if MS.MESSSTELLEN[mid][1] == "zaehler" else [])
        teil = {}
        for k in keys:
            w = snap.get(k)
            if not w:
                teil[k] = {"v": None, "alter": None, "fehler": "", "roh": ""}
                continue
            a = round(jetzt - w["zeit"], 1) if w["zeit"] else None
            teil[k] = {"v": w["v"], "alter": a, "fehler": w["fehler"], "roh": w["roh"],
                       "frisch": a is not None and a <= (6 * 3600 if ":" in k else
                                                         max(alter, 300) if MS.MESSSTELLEN[mid][1] == "temp" else alter)}
        if not m["aktiv"]:
            zustand = "aus"
        elif not m["topic"]:
            zustand = "fehlt"
        elif teil[mid]["v"] is None:
            zustand = "wartet"
        elif not teil[mid].get("frisch"):
            zustand = "alt"
        elif teil[mid]["fehler"]:
            zustand = "fehler"
        else:
            zustand = "ok"
        out[mid] = {"zustand": zustand, "werte": teil}
    for tid in TF.TARIF_IDS:
        w = snap.get("preis:" + tid)
        if w:
            out["preis:" + tid] = {"zustand": "ok" if not w["fehler"] else "fehler",
                                   "werte": {"preis:" + tid: {"v": w["v"], "alter": round(jetzt - w["zeit"], 1) if w["zeit"] else None,
                                                              "fehler": w["fehler"], "roh": w["roh"]}}}
    return out


def daten():
    e = get_energie()
    r = dienst.aktuell() if dienst else None
    tf = e["tarife"]
    tarife_out = {}
    for tid in TF.TARIF_IDS:
        t = tf[tid]
        tarife_out[tid] = {"name": t["name"], "art": t["art"], "laedt_speicher": t["laedt_speicher"],
                           "preis": r["preise"][tid] if r else None,
                           "quelle": r["preis_quelle"][tid] if r else None}
    heute = dienst.heute() if dienst else None
    namen = {mid: m["name"] for mid, m in e["messstellen"].items()}
    aktiv = {mid: bool(m["aktiv"]) for mid, m in e["messstellen"].items()}
    ms_cfg = e["messstellen"]
    zweige = {mid: (MS.effektiver_zweig(ms_cfg, mid) if "zweig" in m else "") for mid, m in ms_cfg.items()}
    eltern = {mid: MS.eltern(ms_cfg, mid) for mid in MS.UNTER}
    gruppen = {mid: ms_cfg[mid].get("gruppe", "") for mid in MS.GRUPPIERBAR}
    return {
        "version": APP_VERSION, "titel": get_config()["web"]["titel"] or "Energie", "zeit": time.time(), "netz_quelle": e.get("netz_quelle", "huawei"),
        "schema": e.get("schema") or {"unter_hinter_haushalt": False, "rest_name": "Allgemeinstrom"},
        "fluss": r, "tarife": tarife_out, "einspeisung_ct": tf["einspeisung_ct"],
        "heute": heute, "namen": namen, "aktiv": aktiv, "zweige": zweige, "eltern": eltern, "gruppen": gruppen,
        "rollen": {z: e["messstellen"][z]["rolle"] for z in ("z1", "z2")},
        "status": {"solar": app_solar.status_kurz(), "wp": app_wp.status_kurz(), "mqtt": mqtt_status(),
                   "energie_fehler": dienst.fehler if dienst else ""},
        "messstellen": messstellen_status(),
        "automatik": app_solar.automatik_status() if app_solar.poller is not None else None,
        "wp": wp_info(),
        "heizung": _hz_snapshot(e["heizung"]) if dienst and e["heizung"]["aktiv"] else [],
        "heizung_aktiv": e["heizung"]["aktiv"],
    }


def preise_daten():
    tf = get_energie()["tarife"]
    jetzt = time.time()
    von = TF.tag_beginn(jetzt)
    bis = von + 2 * 86400
    slots = Quellen.spot_slots()
    out = {"von": von, "bis": bis, "jetzt": jetzt, "boerse": bool(slots), "tarife": {}}
    for tid in TF.TARIF_IDS:
        t = tf[tid]
        if t["art"] == "dynamisch":
            kurve = TF.preiskurve(t, slots, von, bis)
        else:
            p = dienst.aktuell()["preise"][tid] if dienst and dienst.aktuell() else t["fest_ct"]
            kurve = [[von, bis, p]]
        out["tarife"][tid] = {"name": t["name"], "art": t["art"], "kurve": kurve}
    return out


def bilanz_daten(art):
    b = dienst.zeitraum(art)
    tf = get_energie()["tarife"]
    tage = max(1, b["tage"])
    tk = b.get("tag_keys") or []
    grund = {tid: round(TF.grundpreis_tage(tf[tid], tk) if tk else TF.grundpreis_tag(tf[tid]) * tage, 2)
             for tid in TF.TARIF_IDS}
    mittel = {tid: (b["preis_sum"][tid] / b["dauer_s"]) if b["dauer_s"] > 0 else None for tid in TF.TARIF_IDS}
    return dict(b, grundpreis=grund, mittelpreis=mittel, zweige={s: dienst.zweig_von(s) for s in
                                                                  {k.split(">")[1] for k in b["e"]}})


def _hz_snapshot(h):
    namen, wohnung = MS.regler_namen_wohnung(h)
    snap = dienst.messwerte.heizung.snapshot(namen, h["aus"], wohnung)
    if h.get("regler"):              # eigene Topics: nur die eingetragenen Regler, in deren Reihenfolge
        reihe = [r["topic"] for r in h["regler"]]
        da = {g["topic"]: g for g in snap}
        snap = []
        for r in h["regler"]:
            g = da.get(r["topic"]) or {   # eingetragen, aber noch keine Nachricht empfangen
                "topic": r["topic"], "name": r["name"] or r["topic"].rsplit("/", 1)[-1],
                "name_auto": r["topic"].rsplit("/", 1)[-1], "ausgeblendet": r["topic"] in h["aus"],
                "wohnung": r["wohnung"], "raum": "", "modell": "", "verfuegbar": False, "zeit": 0,
                "zonen": [], "mittel": None, "offen": 0, "wartet": True}
            snap.append(g)
    return snap


def monate_daten(n=13):
    """Je Monat: Netzbezug, Arbeitspreis, Grundpreis (anteilig nach erfassten Tagen) je Vertrag."""
    tf = get_energie()["tarife"]
    ms = get_energie()["messstellen"]
    mon, keys = {}, {}
    for key, t in dienst.bilanz.tage_liste(800):
        mon.setdefault(key[:7], []).append(t)
        keys.setdefault(key[:7], []).append(key)
    out = []
    for m in sorted(mon)[-n:]:
        s = summieren(mon[m])
        tarife_m = {}
        for tid in TF.TARIF_IDS:
            kwh = s["netz"][tid] / 1000.0
            arbeit = s["kosten"][tid]
            grund = TF.grundpreis_tage(tf[tid], [k for k, t in zip(keys[m], mon[m]) if t])
            tarife_m[tid] = {"name": tf[tid]["name"], "kwh": round(kwh, 3), "arbeit": round(arbeit, 2),
                             "grund": round(grund, 2), "summe": round(arbeit + grund, 2),
                             "mittel_ct": round(arbeit / kwh * 100, 2) if kwh > 0.001 else None}
        # Verbrauch und Netzkosten je Gruppe (Zuordnung gilt rückwirkend, da je Messstelle gebucht wird)
        gr = {}
        for key_e, wh in s["e"].items():
            z = key_e.split(">", 1)[1]
            if z in ("akku", "einspeisung", "verluste", "differenz"):
                continue
            g = MS.gruppe_von(ms, z) or "ohne Gruppe"
            x = gr.setdefault(g, {"kwh": 0.0, "kosten": 0.0, "pv_kwh": 0.0, "senken": set(), "quellen": {}})
            x["kwh"] += wh / 1000.0
            x["senken"].add(z)
            q = key_e.split(">", 1)[0]
            x["quellen"][q] = x["quellen"].get(q, 0.0) + wh / 1000.0
            if key_e.split(">", 1)[0] in ("pv", "akku"):
                x["pv_kwh"] += wh / 1000.0
        for z, eur in s["k"].items():
            if z in gr.get(MS.gruppe_von(ms, z) or "ohne Gruppe", {}).get("senken", ()):
                gr[MS.gruppe_von(ms, z) or "ohne Gruppe"]["kosten"] += eur
        # eingetragene Gruppen immer aufführen – auch ohne Verbrauch im Monat (z. B. Messstelle noch ohne Werte)
        for mid in MS.GRUPPIERBAR:
            g = (ms[mid].get("gruppe") or "").strip()
            if g:
                gr.setdefault(g, {"kwh": 0.0, "kosten": 0.0, "pv_kwh": 0.0, "senken": set(), "quellen": {}})
        gruppen_m = {g: {"kwh": round(x["kwh"], 3), "kosten": round(x["kosten"], 2),
                         "eigen_pct": round(100 * x["pv_kwh"] / x["kwh"], 1) if x["kwh"] > 0.001 else None,
                         "quellen": {q: round(v, 3) for q, v in x["quellen"].items()},
                         "senken": sorted(x["senken"])} for g, x in gr.items()}
        out.append({"monat": m, "tage": s["tage"], "tarife": tarife_m, "gruppen": gruppen_m,
                    "einsp_kwh": round(s["einsp_wh"] / 1000, 3),
                    "erloes": round(s["erloes"], 2), "zaehler": s["z"]})
    return out


def tage_daten(n):
    out = []
    for key, t in dienst.bilanz.tage_liste(n):
        verbr, quellen = {}, {}
        for k, v in t["e"].items():
            q, z = k.split(">", 1)
            quellen[q] = quellen.get(q, 0.0) + v
            if z not in ("akku", "einspeisung", "verluste", "differenz"):
                verbr[z] = verbr.get(z, 0.0) + v
        out.append({"tag": key, "verbrauch": {k: round(v, 1) for k, v in verbr.items()},
                    "quellen": {k: round(v, 1) for k, v in quellen.items()},
                    "einsp_wh": round(t["einsp_wh"], 1), "kosten": t["kosten"], "erloes": round(t["erloes"], 4),
                    "dauer_s": t["dauer_s"]})
    return out


# --------------------------------------------------------------------------
# Webserver
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "EnergieDashboard/" + APP_VERSION
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def log_message(self, fmt, *args):  # keine Zugriffsprotokolle in der Konsole
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=None, extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache or "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise ValueError("Anfrage zu groß")
        raw = self.rfile.read(n) if n else b"{}"
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON-Objekt erwartet")
        return data

    def _same_origin(self):
        """Schutz gegen Anfragen, die eine fremde Webseite im Browser auslöst (CSRF)."""
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/json":
            return False
        origin = self.headers.get("Origin")
        if origin:
            if origin == "null" or urlparse(origin).netloc.lower() != (self.headers.get("Host") or "").lower():
                return False
        return True

    def _ausleihen(self, cls, prefix):
        """Anfrage an einen Bereich weiterreichen (dessen Handler mit dieser Verbindung)."""
        obj = cls.__new__(cls)
        # Verbindung übernehmen, aber NICHT den Kopfzeilen-Puffer: sonst teilen sich beide
        # dieselbe Liste und die Kopfzeilen dieser Antwort landen bei der nächsten Anfrage
        # auf derselben Keep-Alive-Verbindung noch einmal vor deren Antwort.
        obj.__dict__.update({k: v for k, v in self.__dict__.items() if k != "_headers_buffer"})
        obj.path = self.path[len(prefix):] or "/"
        try:
            getattr(obj, "do_" + self.command)()
        finally:
            self.close_connection = obj.close_connection
            self.__dict__.pop("_headers_buffer", None)

    def _bereich(self):
        p = urlparse(self.path).path
        for prefix, mod in (("/solar", app_solar), ("/wp", app_wp)):
            if p == prefix:
                self._send(301, "", "text/plain", extra={"Location": prefix + "/"})
                return True
            if p.startswith(prefix + "/"):
                if mod.HOST is None or (mod is app_solar and app_solar.poller is None) or \
                        (mod is app_wp and app_wp.abfrage is None):
                    self._send(503, {"fehler": "startet noch"})
                    return True
                self._ausleihen(mod.Handler, prefix)
                return True
        return False

    # ------------------------------------------------------------------
    def do_GET(self):
        if self._bereich():
            return None
        u = urlparse(self.path)
        p = u.path
        q = parse_qs(u.query)
        if p in ("/", "/index.html"):
            title = (get_config()["web"]["titel"] or "Energie").replace("<", "&lt;").replace(">", "&gt;")
            html = (PAGE.replace("__BEREICHE__", Host.bereiche_nav("energie"))
                    .replace("__TITLE__", title).replace("__VERSION__", APP_VERSION))
            return self._send(200, html, "text/html; charset=utf-8")
        if p in ICONS:
            return self._send(200, ICONS[p], "image/png", cache="public, max-age=604800")
        if p == "/favicon.ico":
            return self._send(200, ICONS["/favicon.png"], "image/png", cache="public, max-age=604800")
        if p == "/manifest.webmanifest":
            name = get_config()["web"]["titel"] or "Energie"
            return self._send(200, {
                "name": name, "short_name": name[:12], "start_url": "./", "scope": "/", "display": "standalone",
                "background_color": "#0b0e11", "theme_color": "#0b0e11", "lang": "de",
                "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                          {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                "application/manifest+json; charset=utf-8")
        if p == "/api/data":
            t0 = time.time()
            d = daten()
            dauer = time.time() - t0
            if dauer > 1.0:   # Hinweis für die Fehlersuche, falls die Übersicht stockt
                log(f"Hinweis: /api/data brauchte {dauer:.1f} s")
            return self._send(200, d)
        if p == "/api/verlauf":
            try:
                h = max(0.5, min(72.0, float(q.get("h", ["24"])[0])))
            except ValueError:
                h = 24.0
            from energie.bilanz import VERLAUF_FELDER
            return self._send(200, {"felder": VERLAUF_FELDER, "punkte": dienst.verlauf.get(h)})
        if p == "/api/bilanz":
            art = q.get("zeitraum", ["heute"])[0]
            if art not in ("heute", "gestern", "monat", "vormonat", "jahr"):
                art = "heute"
            return self._send(200, bilanz_daten(art))
        if p == "/api/tage":
            try:
                n = max(1, min(400, int(q.get("n", ["31"])[0])))
            except ValueError:
                n = 31
            return self._send(200, {"tage": tage_daten(n)})
        if p == "/api/monate":
            try:
                n = max(1, min(60, int(q.get("n", ["13"])[0])))
            except ValueError:
                n = 13
            return self._send(200, {"monate": monate_daten(n)})
        if p == "/api/preise":
            return self._send(200, preise_daten())
        if p == "/api/diagramme":
            bereich = q.get("bereich", ["solar"])[0]
            try:
                std = float(q.get("stunden", ["24"])[0])
            except ValueError:
                std = 24
            if bereich not in DG.BEREICHE:
                return self._send(400, {"ok": False, "fehler": "Bereich unbekannt"})
            return self._send(200, {"diagramme": dienst.messwerte.diagramme.daten(bereich, std) if dienst else []})
        if p == "/api/reiter":
            try:
                std = float(q.get("stunden", ["0"])[0])
            except ValueError:
                std = 0
            r = get_energie()["reiter"]
            std = std or r["standard_h"]
            return self._send(200, {"reiter": r, "hoehen": RD.HOEHEN, "zeiten": RD.ZEITEN_H, "stunden": std,
                                    "daten": dienst.messwerte.reiter.daten(std) if dienst else []})
        if p == "/api/reiter/export":
            fn = "diagramme-mk4-" + time.strftime("%Y%m%d") + ".json"
            return self._send(200, json.dumps(RD.nach_mk4(get_energie()["reiter"]), ensure_ascii=False, indent=2),
                              extra={"Content-Disposition": f'attachment; filename="{fn}"'})
        if p == "/api/config":
            cfg = copy.deepcopy(get_config())
            out = {"web": cfg["web"], "mqtt": cfg["mqtt"], "system": cfg["system"], "energie": cfg["energie"]}
            out["mqtt"]["passwort_gesetzt"] = bool(out["mqtt"]["passwort"])
            out["mqtt"]["passwort"] = ""
            return self._send(200, {"config": out, "datei": CONFIG_PATH, "messstellen_info": MS.MESSSTELLEN,
                                    "reihenfolge": MS.REIHENFOLGE, "rollen": MS.ROLLEN, "zweige": MS.ZWEIGE,
                                    "arten": TF.ARTEN, "solar_pin": bool(app_solar.get_config()["steuerung"]["pin"])})
        if p == "/api/mqtt/auswahl":
            c = get_energie()["mqtt"]
            werte = dienst.mqtt_letzte if dienst else []
            return self._send(200, {"ausgeschlossen": c["ausgeschlossen"], "senden": c["senden"],
                                    "basis_topic": c["basis_topic"], "json_topic": c["json_topic"],
                                    "werte": [[t, v] for t, v in werte] + [["json", "(alle Werte als JSON)"]]})
        if p == "/api/log":
            with _log_lock:
                lines = list(LOG)
            return self._send(200, {"zeilen": lines[-400:]})
        return self._send(404, {"fehler": "nicht gefunden"})

    def do_POST(self):
        p = urlparse(self.path).path
        if p.startswith("/solar/") or p.startswith("/wp/"):
            return self._bereich()
        if not self._same_origin():
            log(f"Abgewiesen: Anfrage an {p} von {self.client_address[0]} (fremde Herkunft/kein JSON)")
            return self._send(403, {"ok": False, "fehler": "Anfrage abgewiesen (Herkunft)"})
        try:
            data = self._json_body()
        except (ValueError, UnicodeDecodeError) as e:
            return self._send(400, {"ok": False, "fehler": f"Ungültige Anfrage: {e}"})
        if p == "/api/config":
            return self._save_config(data)
        if p == "/api/messstellen":
            return self._send(200, _messstellen_speichern(self, data))
        if p == "/api/tarife":
            return self._send(200, _tarife_speichern(self, data))
        if p == "/api/diagramme":
            return self._send(200, _diagramme_speichern(self, data))
        if p == "/api/reiter":
            return self._send(200, _reiter_speichern(self, data))
        if p == "/api/reiter/import":
            return self._send(200, _reiter_import(self, data))
        if p == "/api/mqtt/auswahl":
            return self._send(200, _auswahl_speichern(self, data))
        if p == "/api/import":
            return self._send(200, _import(self, data))
        if p == "/api/topics_suchen":
            m = get_config()["mqtt"]
            if not m["host"]:
                return self._send(200, {"ok": False, "fehler": "Erst unter Einstellungen einen MQTT-Broker eintragen"})
            try:
                sek = float(data.get("sekunden") or 6)
            except (TypeError, ValueError):
                sek = 6
            return self._send(200, topics_suchen(m["host"], m["port"], m["benutzer"], m["passwort"], m["client_id"],
                                                 sek, str(data.get("filter") or "")[:60]))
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
                                               str(data.get("client_id") or "energie-dashboard")))
        return self._send(404, {"ok": False, "fehler": "nicht gefunden"})

    def _save_config(self, data):
        old = get_config()
        new = copy.deepcopy(old)
        for sec in ("web", "mqtt", "system"):
            if isinstance(data.get(sec), dict):
                for k, v in data[sec].items():
                    if (sec, k) in RULES:
                        new[sec][k] = v
        if not (data.get("mqtt") or {}).get("passwort"):
            new["mqtt"]["passwort"] = old["mqtt"]["passwort"]
        e = data.get("energie") if isinstance(data.get("energie"), dict) else {}
        if isinstance(e.get("mqtt"), dict):
            for k, v in e["mqtt"].items():
                if k in ENERGIE_MQTT_RULES:
                    new["energie"]["mqtt"][k] = v
        if "max_alter_s" in e:
            new["energie"]["max_alter_s"] = e["max_alter_s"]
        ok, err, cleaned = validate(new)
        if not ok:
            return self._send(200, {"ok": False, "fehler": err})
        set_config(cleaned)
        log(f"Einstellungen gespeichert (von {self.client_address[0]})")
        if cleaned["mqtt"] != old["mqtt"] or cleaned["web"]["port"] != old["web"]["port"]:
            app_wp.master_geaendert()
            app_solar.master_geaendert()
        if cleaned["mqtt"] != old["mqtt"] or cleaned["energie"]["mqtt"]["basis_topic"] != old["energie"]["mqtt"]["basis_topic"]:
            dienst.mqtt.reload()
        if cleaned["system"] != old["system"]:
            app_solar.master_geaendert()
            set_standby_block(cleaned["system"]["standby_verhindern"])
        dienst.poke()
        new_port = cleaned["web"]["port"]
        if new_port != old["web"]["port"]:
            if not port_free(new_port):
                c2 = copy.deepcopy(get_config())
                c2["web"]["port"] = old["web"]["port"]
                set_config(c2)
                app_wp.master_geaendert()
                app_solar.master_geaendert()
                return self._send(200, {"ok": False, "fehler": f"Port {new_port} ist bereits belegt"})
            self._send(200, {"ok": True, "neuer_port": new_port})
            threading.Thread(target=switch_port, args=(new_port,), daemon=True).start()
            return None
        return self._send(200, {"ok": True})


def _energie_aendern(fn):
    """Abschnitt „energie“ ändern, prüfen und speichern -> (ok, fehler, alt, neu)."""
    old = get_config()
    new = copy.deepcopy(old)
    fn(new["energie"])
    ok, err, cleaned = validate(new)
    if not ok:
        return False, err, old, None
    set_config(cleaned)
    return True, "", old, cleaned


def _messstellen_speichern(handler, data):
    def aendern(e):
        if isinstance(data.get("messstellen"), dict):
            e["messstellen"] = data["messstellen"]
        if isinstance(data.get("heizung"), dict):
            e["heizung"] = data["heizung"]
        if "max_alter_s" in data:
            e["max_alter_s"] = data["max_alter_s"]
        if "netz_quelle" in data:
            e["netz_quelle"] = data["netz_quelle"]
        if "schema" in data:
            e["schema"] = data["schema"]
    ok, err, old, new = _energie_aendern(aendern)
    if not ok:
        return {"ok": False, "fehler": err}
    dienst.messwerte.reset()
    if new["energie"]["heizung"]["basis_topic"] != old["energie"]["heizung"]["basis_topic"]:
        dienst.messwerte.heizung.reset()
    dienst.mqtt.reload()            # neu abonnieren
    dienst.poke()
    log(f"Messstellen gespeichert (von {handler.client_address[0]})")
    return {"ok": True}


def _diagramme_speichern(handler, data):
    def aendern(e):
        if isinstance(data.get("diagramme"), list):
            e["diagramme"] = data["diagramme"]
    ok, err, old, new = _energie_aendern(aendern)
    if not ok:
        return {"ok": False, "fehler": err}
    dienst.mqtt.reload()            # Topics neu abonnieren
    log(f"Diagramme gespeichert: {len(new['energie']['diagramme'])} (von {handler.client_address[0]})")
    return {"ok": True}


def _reiter_speichern(handler, data):
    """Reiter „Diagramme“ speichern (Bearbeiten im Programm)."""
    if not isinstance(data.get("reiter"), dict):
        return {"ok": False, "fehler": "Konfiguration fehlt"}

    def aendern(e):
        e["reiter"] = data["reiter"]
    ok, err, old, new = _energie_aendern(aendern)
    if not ok:
        return {"ok": False, "fehler": err}
    dienst.mqtt.reload()
    log(f"Reiter Diagramme gespeichert: {len(new['energie']['reiter']['diagramme'])} Diagramme "
        f"(von {handler.client_address[0]})")
    return {"ok": True}


def _reiter_import(handler, data):
    """config.json des MQTT-Dashboard-MK4 übernehmen (modus "ersetzen" oder "anhaengen")."""
    try:
        roh, info = RD.aus_mk4(data.get("datei"))
    except ValueError as ex:
        return {"ok": False, "fehler": str(ex)}
    neu_r, fehler = RD.pruefen(roh)
    if data.get("modus") == "anhaengen":
        neu_r, f2 = RD.pruefen(RD.zusammenfuehren(get_energie()["reiter"], neu_r))
        fehler = fehler + [f for f in f2 if f not in fehler]
    elif "spalten" not in roh:
        neu_r["spalten"] = get_energie()["reiter"]["spalten"]
    if not neu_r["diagramme"] and not info["diagramme"]:
        return {"ok": False, "fehler": "Die Datei enthält keine Diagramme"}

    def aendern(e):
        e["reiter"] = neu_r
    ok, err, old, new = _energie_aendern(aendern)
    if not ok:
        return {"ok": False, "fehler": err}
    dienst.mqtt.reload()
    r = new["energie"]["reiter"]
    text = (f"{info['format']}: {len(r['diagramme'])} Diagramme, {len(r['gruppen'])} Gruppen, "
            f"{len(r['virtuell'])} virtuelle Topics übernommen")
    if info["ignoriert"]:
        text += f" · {info['ignoriert']} Schalter/Anzeigen nicht übernommen (nur Diagramme)"
    log(f"Reiter Diagramme importiert – {text} (von {handler.client_address[0]})")
    return {"ok": True, "text": text, "hinweise": fehler[:20]}


def _tarife_speichern(handler, data):
    def aendern(e):
        if isinstance(data.get("tarife"), dict):
            e["tarife"] = data["tarife"]
    ok, err, old, new = _energie_aendern(aendern)
    if not ok:
        return {"ok": False, "fehler": err}
    t_alt, t_neu = old["energie"]["tarife"], new["energie"]["tarife"]
    if any(t_alt[i].get("mqtt_topic") != t_neu[i].get("mqtt_topic") or t_alt[i]["art"] != t_neu[i]["art"]
           for i in TF.TARIF_IDS):
        dienst.mqtt.reload()
    for i in TF.TARIF_IDS:
        if t_alt[i]["name"] != t_neu[i]["name"]:
            log(f"Tarif umbenannt: „{t_alt[i]['name']}“ → „{t_neu[i]['name']}“")
    log(f"Tarife gespeichert (von {handler.client_address[0]})")
    dienst.poke()
    return {"ok": True}


def _auswahl_speichern(handler, data):
    aus = app_solar.clean_excluded(data.get("ausgeschlossen"))
    if aus is None:
        return {"ok": False, "fehler": "ungültige Auswahl"}
    alt = set(get_energie()["mqtt"]["ausgeschlossen"])

    def aendern(e):
        e["mqtt"]["ausgeschlossen"] = aus
    ok, err, _old, new = _energie_aendern(aendern)
    if not ok:
        return {"ok": False, "fehler": err}
    added, removed = sorted(set(aus) - alt), sorted(alt - set(aus))
    dienst.mqtt.exclude_topics(added, clear_retained=new["energie"]["mqtt"]["retain"])
    dienst.mqtt.forget_topics(removed)
    if added or removed:
        log(f"Energie-MQTT-Auswahl geändert von {handler.client_address[0]}: {len(aus)} Werte werden nicht gesendet")
    return {"ok": True, "ausgeschlossen": aus}


def _broker_uebernehmen(new, alt_mqtt, quelle):
    """Broker aus einer alten config.json übernehmen, wenn hier noch keiner eingetragen ist."""
    if not isinstance(alt_mqtt, dict) or new["mqtt"]["host"] or not str(alt_mqtt.get("host") or "").strip():
        return False
    new["mqtt"].update(host=str(alt_mqtt.get("host")).strip(), aktiv=bool(alt_mqtt.get("aktiv", True)))
    for k in ("port", "benutzer", "passwort"):
        if alt_mqtt.get(k) not in (None, ""):
            new["mqtt"][k] = alt_mqtt[k]
    log(f"Import: MQTT-Broker aus {quelle} übernommen")
    return True


def _import(handler, data):
    """Einstellungen aus den bisherigen Programmen übernehmen (deren config.json)."""
    art = data.get("art")
    alt = data.get("config")
    if not isinstance(alt, dict):
        return {"ok": False, "fehler": "Keine gültige config.json"}
    who = handler.client_address[0]
    new = copy.deepcopy(get_config())
    if art == "wp":
        if not isinstance(alt.get("gateway"), dict):
            return {"ok": False, "fehler": "Das ist keine config.json des Bosch-WP-Dashboards (Abschnitt „gateway“ fehlt)"}
        cfg = copy.deepcopy(app_wp.DEFAULT_CONFIG)
        app_wp.merge(cfg, alt)
        _ok, _err, cl = app_wp.validate(cfg)
        am = alt.get("mqtt") if isinstance(alt.get("mqtt"), dict) else {}
        new["waermepumpe"] = {"titel": cl["web"]["titel"] or "Wärmepumpe", "gateway": cl["gateway"],
                              "mqtt": dict({"senden": am.get("aktiv", True) is not False},
                                           **{k: cl["mqtt"][k] for k in app_wp.MQTT_EIGENE})}
        broker = _broker_uebernehmen(new, am, "dem Bosch-WP-Dashboard")
        ok, err, cleaned = validate(new)
        set_config(cleaned)
        app_wp.neu_laden()
        if broker:
            app_solar.master_geaendert()
            dienst.mqtt.reload()
        log(f"Import: Einstellungen des Bosch-WP-Dashboards übernommen (von {who})")
        return {"ok": True, "text": "Wärmepumpe übernommen" + (" (inkl. MQTT-Broker)" if broker else "")
                + (" – Token vorhanden" if cl["gateway"]["token"] else " – kein Token in der Datei")}
    if art == "solar":
        if not isinstance(alt.get("wechselrichter"), dict):
            return {"ok": False, "fehler": "Das ist keine config.json des Huawei-Solar-Dashboards (Abschnitt „wechselrichter“ fehlt)"}
        pin_jetzt = app_solar.get_config()["steuerung"]["pin"]
        if pin_jetzt:     # Import ersetzt PIN und bestätigte Anlage -> aktuelle PIN nötig
            res = app_solar.check_pin(str(data.get("pin") or ""), pin_jetzt, who)
            if res:
                return res
        sec, cl = app_solar.alte_konfig_umwandeln(alt)
        # Sicherer Zustand nach dem Import: nichts schreibt, bis es bewusst wieder freigegeben wird
        sec["steuerung"]["aktiv"] = False
        sec["steuerung"]["einspeisung_erlaubt"] = False
        sec["smart"]["probebetrieb"] = True
        sec["lastspitze"]["probebetrieb"] = True
        new["solar"] = sec
        sy = alt.get("system") if isinstance(alt.get("system"), dict) else {}
        if isinstance(sy.get("standby_verhindern"), bool):
            new["system"]["standby_verhindern"] = sy["standby_verhindern"]
        broker = _broker_uebernehmen(new, alt.get("mqtt"), "dem Huawei-Solar-Dashboard")
        ok, err, cleaned = validate(new)
        set_config(cleaned)
        app_solar.neu_laden()
        if broker:
            app_wp.master_geaendert()
            dienst.mqtt.reload()
        log(f"Import: Einstellungen des Huawei-Solar-Dashboards übernommen (von {who}) – Steuerung gesperrt, "
            "Smart-Laden und Lastspitzen im Probebetrieb")
        return {"ok": True, "text": "Solaranlage übernommen" + (" (inkl. MQTT-Broker)" if broker else "")
                + ". Zur Sicherheit ist die Steuerung gesperrt und Smart-Laden/Lastspitzen stehen auf Probebetrieb – "
                  "unter Solar → Einstellungen bzw. Steuerung wieder freigeben."}
    return {"ok": False, "fehler": "Unbekannte Art des Imports"}


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("0.0.0.0", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"   # unter Windows würde sonst ein belegter Port nicht erkannt


_server = None
_server_lock = threading.Lock()


def start_server(port):
    global _server
    srv = Server(("0.0.0.0", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True, name=f"Web:{port}").start()
    with _server_lock:
        _server = srv
    log(f"Webseite erreichbar unter http://{local_ip()}:{port}/  (lokal: http://127.0.0.1:{port}/)")
    return srv


def switch_port(new_port):
    time.sleep(0.5)
    with _server_lock:
        old = _server
    try:
        start_server(new_port)
    except OSError as e:
        log(f"Port {new_port} konnte nicht geöffnet werden: {e}")
        return
    time.sleep(1.5)
    if old:
        old.shutdown()
        old.server_close()


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


# --------------------------------------------------------------------------
def main():
    global dienst
    if os.name == "nt":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    if "--version" in sys.argv:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0
    os.makedirs(DATA_DIR, exist_ok=True)
    threading.Thread(target=_log_writer, daemon=True, name="Protokoll").start()
    log(f"{APP_NAME} v{APP_VERSION} startet")
    load_config()
    windows_setup()
    log(f"Einstellungen: {CONFIG_PATH}")
    host = Host()
    app_solar.init(host)
    app_wp.init(host)
    app_solar.start()
    app_wp.start()
    dienst = EnergieDienst(get_energie, get_config, log, host.daten_dir("energie"), Quellen())
    dienst.start()

    port = get_config()["web"]["port"]
    try:
        start_server(port)
    except OSError as e:
        log(f"Port {port} ist belegt ({e}). Bitte in config.json einen anderen Port eintragen.")
        app_solar.stop()
        app_wp.stop()
        time.sleep(0.5)
        if getattr(sys, "frozen", False):
            input("Enter zum Beenden …")
        return 1
    try:
        import signal

        def _term(*_):
            raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, _term)
    except (ImportError, ValueError, AttributeError):
        pass
    if not get_config()["mqtt"]["host"]:
        log("Noch kein MQTT-Broker eingestellt – für die Messstellen (Shelly, Zähler, Heizung) unter "
            "EINSTELLUNGEN eintragen.")
    n = 0
    try:
        while True:
            time.sleep(2)
            n += 1
            app_wp.watchdog()
            if n % 3 == 0:
                app_solar.watchdog()
            if not dienst.is_alive():
                log("Energie-Thread war beendet – wird neu gestartet")
                alt = dienst
                dienst = EnergieDienst(get_energie, get_config, log, host.daten_dir("energie"), Quellen())
                alt.mqtt.stop()
                dienst.start()
            if not dienst.mqtt.is_alive():
                log("Energie-MQTT-Thread war beendet – wird neu gestartet")
                from solar.mqtt import MqttPublisher
                dienst.mqtt = MqttPublisher(dienst._mqtt_cfg, log, subscriptions=dienst.messwerte.topics,
                                            on_message=dienst.messwerte.on_message)
                dienst.mqtt.start()
    except KeyboardInterrupt:
        log("Beende …")
    finally:
        app_solar.stop()          # beendet zuerst eigene Netzladung/Entladung
        app_wp.stop()
        dienst.stop()
        time.sleep(0.5)           # Protokoll-Thread schreiben lassen
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
