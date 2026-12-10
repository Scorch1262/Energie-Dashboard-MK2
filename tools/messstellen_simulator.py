"""Simulator der MQTT-Messstellen – zum Ausprobieren ohne echte Geräte.

Sendet an einen MQTT-Broker:
- Shelly „Wärmepumpe außen“ (Verdichter, moduliert) und „Wärmepumpe innen“ (Pumpen +
  Heizstab, der jede Stunde von Minute 20 bis 30 mit ca. 3 kW zuheizt)
- Shelly „Solaranlage inkl. Speicher“ (Wechselrichter-Leistung)
- Zähler Z1 (Netzanschluss) und Z2 (Wärmepumpe) im Format des bitShake/Tasmota-Skripts:
  /Keller/Schaltschrank/Z1/power, …/e_in, …/e_out
- zwei Fußbodenheizungsaktoren wie die HmIP-MQTT-Bridge (…/json)
- optional zwei Wohnungen (--wohnungen)
- optional Rohrtemperaturen an der Wärmepumpe (--rohre)
- optional Geräte je Wohnung: Waschmaschine, Trockner, E-Fahrrad (--geraete, mit --wohnungen
  wird ihr Verbrauch im Wohnungszähler mitgezählt)

Mit --dashboard http://127.0.0.1:8100 liest der Simulator die Werte des simulierten
Wechselrichters aus dem laufenden Programm, damit Z1 und der Solar-Shelly zusammenpassen
(Z1 = Wärmepumpe − Huawei-Zähler).

    python tools/messstellen_simulator.py --broker 127.0.0.1 --port 1883 [--dashboard http://127.0.0.1:8100]
"""

import argparse
import json
import math
import os
import random
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solar.mqtt import MqttConnection, MqttError  # noqa: E402

T_WP_AUSSEN = "shellypro3em-wp-aussen/Power"
T_WP_INNEN = "shellypmmini-wp-innen/Power"
T_SOLAR = "shelly3em-solar/Power"
T_Z = "/Keller/Schaltschrank/{z}/{w}"
T_WOHNUNG = "shellypmmini-wohnung{n}/Power"
T_GERAET = "shellyplugs-{g}{n}/Power"
T_ROHR = "heizraum/temperatur/{r}"


def huawei_lesen(url):
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/solar/api/data", timeout=3) as r:
            d = json.load(r)
        w = d.get("werte") or {}
        if not (d.get("wechselrichter") or {}).get("verbunden"):
            return None
        return w
    except (OSError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--dashboard", default="", help="Adresse des Energie-Dashboards (für passende Z1-Werte)")
    ap.add_argument("--takt", type=float, default=2.0)
    ap.add_argument("--wohnungen", action="store_true")
    ap.add_argument("--geraete", action="store_true")
    ap.add_argument("--rohre", action="store_true")
    ap.add_argument("--hmip-basis", default="homematic")
    a = ap.parse_args()

    zaehler = {"Z1": {"e_in": 10.862, "e_out": 352.078}, "Z2": {"e_in": 4211.5, "e_out": 0.0}}
    t0 = time.time()
    conn = None
    letzte = time.time()
    hm_letzt = 0
    while True:
        try:
            if conn is None:
                conn = MqttConnection(a.broker, a.port, f"messstellen-sim-{os.getpid()}")
                conn.connect()
                print(f"verbunden mit {a.broker}:{a.port}", flush=True)
            jetzt = time.time()
            dt = jetzt - letzte
            letzte = jetzt
            lt = time.localtime(jetzt)
            phase = (jetzt - t0) / 600.0
            aussen = max(0.0, 1400 + 900 * math.sin(phase * 2 * math.pi) + random.uniform(-60, 60))
            heizstab = 3100 + random.uniform(-80, 80) if 20 <= lt.tm_min < 30 else 0.0
            innen = 45 + random.uniform(-5, 5) + heizstab
            wp = aussen + innen
            hw = huawei_lesen(a.dashboard) if a.dashboard else None
            if hw and hw.get("wr_leistung") is not None:
                wr = float(hw["wr_leistung"])
                hn = float(hw.get("netz_leistung") or 0.0)
            else:
                wr = max(0.0, 4000 * math.sin(math.pi * ((lt.tm_hour + lt.tm_min / 60) - 6) / 12)) if 6 <= lt.tm_hour < 18 else 0.0
                hn = wr - 700.0
            z1 = wp - hn + random.uniform(-15, 15)
            ger = {}
            if a.geraete:
                for n in (1, 2):
                    ger[("waschmaschine", n)] = max(0.0, 2000 * math.sin(phase * 5 + n)) if math.sin(phase * 5 + n) > 0.6 else 4.0
                    ger[("trockner", n)] = max(0.0, 2400 * math.sin(phase * 4 + 2 * n)) if math.sin(phase * 4 + 2 * n) > 0.5 else 1.5
                    ger[("ebike", n)] = 110.0 + 10 * math.sin(phase + n) if (int(phase * 3) + n) % 2 else 0.5
            wohn = [350 + 200 * math.sin(phase * 3 + n) + sum(v for (g, k), v in ger.items() if k == n)
                    for n in (1, 2)] if a.wohnungen else []
            zaehler["Z1"]["e_in"] += max(0.0, z1) * dt / 3.6e6
            zaehler["Z1"]["e_out"] += max(0.0, -z1) * dt / 3.6e6
            zaehler["Z2"]["e_in"] += wp * dt / 3.6e6
            pub = [(T_WP_AUSSEN, f"{aussen:.1f}"), (T_WP_INNEN, f"{innen:.1f}"), (T_SOLAR, f"{wr:.1f}"),
                   (T_Z.format(z="Z1", w="power"), f"{z1:.0f}"), (T_Z.format(z="Z2", w="power"), f"{wp:.0f}")]
            for z in ("Z1", "Z2"):
                pub += [(T_Z.format(z=z, w="e_in"), f"{zaehler[z]['e_in']:.3f}"),
                        (T_Z.format(z=z, w="e_out"), f"{zaehler[z]['e_out']:.3f}")]
            for i, w in enumerate(wohn, 1):
                pub.append((T_WOHNUNG.format(n=i), f"{w:.1f}"))
            for (g, n), v in ger.items():
                pub.append((T_GERAET.format(g=g, n=n), f"{v:.1f}"))
            if a.rohre:
                vl = 34 + 4 * math.sin(phase * 2)
                for r, v in (("wp_vl", vl), ("wp_rl", vl - 5.2), ("hz_vl", vl - 1.1), ("hz_rl", vl - 6.0),
                             ("zirk", 46 + 2 * math.sin(phase)), ("kw", 11.5), ("ww", 51 + math.sin(phase))):
                    pub.append((T_ROHR.format(r=r), f"{v:.2f}"))
            if jetzt - hm_letzt > 30:
                hm_letzt = jetzt
                eg = {"name": "Fußbodenheizung EG", "raum": "Technik", "modell": "HmIP-FAL230-C6", "verfuegbar": True}
                for n, zone in enumerate(("bad", "kueche", "wohnzimmer", "flur")):
                    eg[f"{zone}/ventil"] = round(max(0, min(100, 45 + 40 * math.sin(phase + n))))
                    eg[f"{zone}/ventil_status"] = "Ventil ist eingestellt"
                    eg[f"{zone}/ventiltemperatur"] = round(27 + 3 * math.sin(phase + n), 1)
                og = {"name": "Fußbodenheizung OG", "raum": "Flur OG", "modell": "HmIP-FAL24-C6", "verfuegbar": True}
                for k in range(1, 7):
                    og[f"ventil_{k}"] = round(max(0, min(100, 30 + 50 * math.sin(phase * 1.3 + k))))
                pub += [(f"{a.hmip_basis}/technik/fussbodenheizung-eg/json", json.dumps(eg, ensure_ascii=False)),
                        (f"{a.hmip_basis}/flur-og/fussbodenheizung-og/json", json.dumps(og, ensure_ascii=False)),
                        (f"{a.hmip_basis}/technik/fussbodenheizung-eg/bad/ventil", str(eg["bad/ventil"]))]
            for t, p in pub:
                conn.publish(t, p, retain=True)
            time.sleep(a.takt)
        except (OSError, MqttError) as e:
            print(f"MQTT: {e} – neuer Versuch in 3 s", flush=True)
            if conn:
                conn.disconnect()
            conn = None
            time.sleep(3)
        except KeyboardInterrupt:
            break


if __name__ == "__main__":
    main()
