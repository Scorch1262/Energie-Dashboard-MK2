"""Einheitentests: Energiefluss, Tarife, Messstellen, Bilanz (nur Standardbibliothek, kein Netzwerk)."""

import os
import random
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from energie import fluss, messstellen, tarife  # noqa: E402
from energie.bilanz import Bilanz, summieren  # noqa: E402


def summen(m):
    q, s = {}, {}
    for quelle, ziele in m.items():
        for senke, w in ziele.items():
            q[quelle] = q.get(quelle, 0) + w
            s[senke] = s.get(senke, 0) + w
    return q, s


class Fluss(unittest.TestCase):
    def test_pv_deckt_alles(self):
        r = fluss.berechnen(dict(pv=6000, akku=1500, wr=4300, huawei_netz=1800, wp_innen=300, wp_aussen=1500,
                                 unter=[{"id": "wohnung1", "zweig": "haus", "w": 800}]))
        m = r["matrix"]
        self.assertEqual(set(m), {"pv"})
        self.assertAlmostEqual(m["pv"]["akku"], 1500)
        self.assertAlmostEqual(m["pv"]["wohnung1"], 800)
        self.assertAlmostEqual(m["pv"]["haushalt"], 1700)
        self.assertAlmostEqual(r["werte"]["netz"], 0)
        self.assertEqual(r["werte"]["autarkie_pct"], 100)

    def test_kaskade_netz_zuerst_in_die_wp(self):
        # Haushaltszweig gibt 500 W ab, WP braucht 2000 W -> 1500 W aus dem Netz, alles WP-Tarif
        r = fluss.berechnen(dict(pv=2600, akku=0, wr=2500, huawei_netz=500, wp_innen=200, wp_aussen=1800))
        q, s = summen(r["matrix"])
        self.assertAlmostEqual(r["quellen"]["netz_wp"], 1500)
        self.assertAlmostEqual(r["quellen"]["netz_haus"], 0)
        self.assertAlmostEqual(s["wp_innen"] + s["wp_aussen"], 2000)
        self.assertAlmostEqual(r["matrix"]["pv"]["wp_innen"] + r["matrix"]["pv"]["wp_aussen"], 500)

    def test_netzladung_des_speichers_gehoert_zum_haushaltstarif(self):
        r = fluss.berechnen(dict(pv=0, akku=3000, wr=-3100, huawei_netz=-3500, wp_innen=40, wp_aussen=0))
        m = r["matrix"]
        self.assertAlmostEqual(m["netz_haus"]["akku"], 3000)
        self.assertAlmostEqual(m["netz_haus"]["haushalt"], 400)
        self.assertAlmostEqual(m["netz_wp"]["wp_innen"], 40)
        self.assertAlmostEqual(r["werte"]["verluste"], 100)

    def test_einspeisung_nie_aus_dem_netz(self):
        r = fluss.berechnen(dict(pv=8000, akku=0, wr=7800, huawei_netz=7000, wp_innen=50, wp_aussen=0, netz_z1=-6950))
        self.assertNotIn("einspeisung", r["matrix"].get("netz_haus", {}))
        self.assertAlmostEqual(r["matrix"]["pv"]["einspeisung"], 6950)

    def test_z2_als_ersatz_fuer_shellys(self):
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-300, wp_z2=2500))
        self.assertEqual(r["herkunft"]["wp"], "Zähler des WP-Zweigs")
        self.assertAlmostEqual(r["senken"]["wp"], 2500)
        self.assertAlmostEqual(r["werte"]["netz"], 2800)

    def test_ohne_wechselrichter_shelly_ersatz(self):
        r = fluss.berechnen(dict(solar_shelly=1500, wp_innen=100, wp_aussen=900, netz_z1=200))
        self.assertIn("Shelly", r["herkunft"]["solar"])
        self.assertAlmostEqual(r["werte"]["haus"], 700)

    def test_unterzaehler_hinter_wp_zaehler(self):
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-500, wp_innen=100, wp_aussen=1000,
                                 unter=[{"id": "ladepunkt1", "zweig": "wp", "w": 11000}]))
        self.assertAlmostEqual(r["matrix"]["netz_wp"]["ladepunkt1"], 11000)
        self.assertAlmostEqual(r["quellen"]["netz_haus"], 500)

    def test_nichts_bekannt(self):
        r = fluss.berechnen({})
        self.assertFalse(r["vollstaendig"])
        self.assertEqual(r["matrix"], {})

    def test_zufall_bilanz_stimmt_immer(self):
        rnd = random.Random(7)
        for _ in range(20000):
            pv = rnd.choice([0, rnd.uniform(0, 12000)])
            akku = rnd.uniform(-5000, 5000)
            wr = pv - akku - rnd.uniform(0, 300) if rnd.random() < 0.8 else rnd.uniform(-5000, 9000)
            e = dict(pv=pv, akku=akku, wr=wr, huawei_netz=rnd.uniform(-8000, 8000),
                     wp_innen=rnd.choice([None, rnd.uniform(-20, 4000)]), wp_aussen=rnd.choice([None, rnd.uniform(0, 4000)]),
                     wp_z2=rnd.choice([None, rnd.uniform(0, 6000)]), wp_gateway=rnd.choice([None, rnd.uniform(0, 5000)]),
                     netz_z1=rnd.choice([None, rnd.uniform(-9000, 9000)]),
                     unter=[{"id": u, "zweig": rnd.choice(["haus", "wp"]), "w": rnd.choice([None, rnd.uniform(0, 3000)])}
                            for u in ("wohnung1", "ladepunkt1") if rnd.random() < 0.5])
            r = fluss.berechnen(e)
            m = r["matrix"]
            for qq, ziele in m.items():
                for ss, w in ziele.items():
                    self.assertGreaterEqual(w, 0, (qq, ss, e))
                    self.assertNotEqual((qq, ss), ("netz_haus", "einspeisung"))
                    self.assertNotEqual((qq, ss), ("netz_wp", "einspeisung"))
                    self.assertNotEqual((qq, ss), ("netz_wp", "akku"))
            q, s = summen(m)
            # Quellen = Senken (bis auf Rundung)
            self.assertAlmostEqual(sum(q.values()), sum(s.values()), delta=2.0)
            # WP-Tarif nie mehr als der WP-Zweig
            wp_senken = sum(w for k, w in s.items() if k in ("wp", "wp_innen", "wp_aussen", "wohnung1", "ladepunkt1")
                            and any(u["id"] == k and u["zweig"] == "wp" for u in e["unter"]) or k in ("wp", "wp_innen", "wp_aussen"))
            self.assertLessEqual(q.get("netz_wp", 0), wp_senken + 2.0, e)
            # Netz-Bezug = Summe beider Tarife
            self.assertAlmostEqual(r["quellen"]["netz_haus"] + r["quellen"]["netz_wp"], r["werte"]["bezug"], delta=0.5)

    def test_anteile(self):
        a = fluss.anteile({"pv": {"wp": 400}, "netz_wp": {"wp": 600}}, "wp")
        self.assertEqual(a, {"pv": 40.0, "netz_wp": 60.0})


class Tarife(unittest.TestCase):
    def test_standard(self):
        t, f = tarife.pruefen(None)
        self.assertEqual(f, [])
        self.assertTrue(t["haus"]["laedt_speicher"])

    def test_dynamischer_preis(self):
        t, _ = tarife.pruefen({"haus": {"aufschlag_ct": 20, "mwst_pct": 19}})
        p, q = tarife.preis(t["haus"], 0, lambda ts: 100.0)       # 100 €/MWh = 10 ct
        self.assertEqual(q, "boerse")
        self.assertAlmostEqual(p, 35.7)
        p, q = tarife.preis(t["haus"], 0, lambda ts: None)
        self.assertEqual(q, "ersatz")

    def test_namen_und_fehler(self):
        t, f = tarife.pruefen({"haus": {"name": "Tibber"}, "wp": {"name": "", "art": "xyz", "mqtt_topic": "a/#"}})
        self.assertEqual(t["haus"]["name"], "Tibber")
        self.assertEqual(t["wp"]["name"], "Wärmepumpe")
        self.assertEqual(t["wp"]["art"], "dynamisch")
        self.assertTrue(f)

    def test_mqtt_preis(self):
        t, _ = tarife.pruefen({"wp": {"art": "mqtt", "mqtt_topic": "tibber/preis"}})
        self.assertEqual(tarife.preis(t["wp"], 0, None, lambda: 23.4), (23.4, "mqtt"))
        self.assertEqual(tarife.preis(t["wp"], 0, None, lambda: None)[1], "ersatz")

    def test_wp_vertrag_laedt_nie_speicher(self):
        t, _ = tarife.pruefen({"wp": {"laedt_speicher": True}})
        self.assertFalse(t["wp"]["laedt_speicher"])


class Messstellen(unittest.TestCase):
    def test_pruefen(self):
        m, f = messstellen.pruefen({"z1": {"rolle": "wp"}, "z2": {"rolle": "wp"}, "wp_innen": {"topic": "a/#"}})
        self.assertTrue(f)
        self.assertEqual(m["wp_innen"]["topic"], "")
        self.assertNotEqual(m["z1"]["rolle"], m["z2"]["rolle"])

    def test_klimaanlagen(self):
        m, f = messstellen.pruefen({"klima1": {"aktiv": True, "name": "Klima Büro", "topic": "k/Power", "zweig": "wp"}})
        self.assertEqual(f, [])
        self.assertTrue(m["klima1"]["aktiv"])
        self.assertEqual(m["klima1"]["zweig"], "wp")
        self.assertFalse(m["klima2"]["aktiv"])
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-900, wp_innen=50, wp_aussen=0,
                                 unter=[{"id": "klima1", "zweig": "haus", "w": 700}]))
        self.assertAlmostEqual(r["matrix"]["netz_haus"]["klima1"], 700)

    def test_netz_quelle_huawei_wie_reiter_solar(self):
        # Z1 zu anderem Zeitpunkt gemessen: Haushalt muss trotzdem genau Wechselrichter − Huawei-Zähler sein
        e = dict(pv=3000, akku=1000, wr=1900, huawei_netz=400, wp_innen=100, wp_aussen=900, netz_z1=900,
                 solar_shelly=1880)
        r = fluss.berechnen(e)
        self.assertAlmostEqual(r["werte"]["haus"], 1500, delta=1)
        self.assertAlmostEqual(r["werte"]["haus_huawei"], 1500, delta=1)
        self.assertAlmostEqual(r["werte"]["netz"], 600, delta=1)        # 1000 WP − 400 Abgabe
        self.assertAlmostEqual(r["werte"]["netz_z1"], 900, delta=1)
        self.assertFalse([h for h in r["hinweise"] if "Shelly" in h])
        r2 = fluss.berechnen(dict(e, netz_quelle="z1"))
        self.assertAlmostEqual(r2["werte"]["netz"], 900, delta=1)
        self.assertAlmostEqual(r2["werte"]["haus"], 1800, delta=1)

    def test_shelly_gegenprobe(self):
        r = fluss.berechnen(dict(pv=3000, akku=0, wr=2900, huawei_netz=0, wp_innen=0, wp_aussen=0,
                                 solar_shelly=1200))
        self.assertTrue([h for h in r["hinweise"] if "Shelly" in h])
        self.assertEqual(r["werte"]["solar_shelly"], 1200)

    def test_geraete_in_wohnung(self):
        # Waschmaschine hängt hinter dem Zähler von Wohnung 1: dort abziehen, keine Doppelzählung
        m, f = messstellen.pruefen({"wohnung1": {"aktiv": True, "topic": "w1"},
                                     "waschmaschine1": {"aktiv": True, "topic": "wm1", "teil_von": "wohnung1", "gruppe": " Wohnung  EG "},
                                     "trockner1": {"aktiv": True, "topic": "t1", "teil_von": "garage"}})
        self.assertEqual(f, [])
        self.assertEqual(m["waschmaschine1"]["teil_von"], "wohnung1")
        self.assertEqual(m["waschmaschine1"]["gruppe"], "Wohnung EG")
        self.assertEqual(m["trockner1"]["teil_von"], "")
        self.assertEqual(messstellen.eltern(m, "waschmaschine1"), "wohnung1")
        self.assertEqual(messstellen.gruppe_von(m, "waschmaschine1"), "Wohnung EG")
        self.assertIn("ebike2", messstellen.UNTER)
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-3000, wp_innen=0, wp_aussen=0,
                                 unter=[{"id": "wohnung1", "zweig": "haus", "w": 2500},
                                        {"id": "waschmaschine1", "zweig": "haus", "in": "wohnung1", "w": 2000}]))
        self.assertAlmostEqual(r["senken"]["wohnung1"], 500, delta=1)
        self.assertAlmostEqual(r["senken"]["waschmaschine1"], 2000, delta=1)
        self.assertAlmostEqual(r["senken"]["haushalt"], 500, delta=1)
        # Gerät zeigt mehr als die Wohnung -> begrenzen, Hinweis
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-3000, wp_innen=0, wp_aussen=0,
                                 unter=[{"id": "wohnung1", "name": "Wohnung EG", "zweig": "haus", "w": 1000},
                                        {"id": "waschmaschine1", "zweig": "haus", "in": "wohnung1", "w": 2000}]))
        self.assertAlmostEqual(r["senken"]["waschmaschine1"], 1000, delta=1)
        self.assertTrue([h for h in r["hinweise"] if "Wohnung EG" in h])

    def test_freie_messstellen(self):
        self.assertEqual(len(messstellen.FREI), 12)
        self.assertIn("frei1", messstellen.UNTER)
        self.assertIn("frei12", messstellen.GRUPPIERBAR)
        m, f = messstellen.pruefen({"wohnung1": {"aktiv": True, "topic": "w1"},
                                     "frei1": {"aktiv": True, "name": "Sauna", "topic": "sauna/power", "teil_von": "wohnung1"},
                                     "frei2": {"aktiv": True, "name": "Gartenhaus", "topic": "garten/power", "zweig": "wp"}})
        self.assertEqual(f, [])
        self.assertEqual(m["frei1"]["name"], "Sauna")
        self.assertEqual(messstellen.eltern(m, "frei1"), "wohnung1")
        self.assertEqual(messstellen.effektiver_zweig(m, "frei2"), "wp")
        # im Allgemeinstrom: Teil des Haushalt-Rests, Vertrag Haushalt, wird vom Rest abgezogen
        m2, f2 = messstellen.pruefen({"frei4": {"aktiv": True, "name": "Treppenhaus", "topic": "th/p", "teil_von": "haushalt", "zweig": "wp"}})
        self.assertEqual(f2, [])
        self.assertEqual(messstellen.eltern(m2, "frei4"), "haushalt")
        self.assertEqual(messstellen.effektiver_zweig(m2, "frei4"), "haus")
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-1000, wp_innen=0, wp_aussen=0,
                                 unter=[{"id": "frei4", "zweig": "haus", "in": "haushalt", "w": 300}]))
        self.assertAlmostEqual(r["senken"]["frei4"], 300, delta=1)
        self.assertAlmostEqual(r["senken"]["haushalt"], 700, delta=1)
        self.assertEqual(m["frei3"]["name"], "Eigene Messstelle 3")
        self.assertFalse(m["frei3"]["aktiv"])

    def test_parallel_am_wp_zaehler(self):
        # Klima am WP-Zähler: zählt zum WP-Zweig, aber nicht zur Wärmepumpe selbst
        r = fluss.berechnen(dict(pv=0, akku=0, wr=0, huawei_netz=-500, wp_innen=100, wp_aussen=900,
                                 unter=[{"id": "klima1", "zweig": "wp", "w": 400}]))
        self.assertAlmostEqual(r["werte"]["wp"], 1400, delta=1)
        self.assertAlmostEqual(r["werte"]["waermepumpe"], 1000, delta=1)
        self.assertAlmostEqual(r["senken"]["klima1"], 400, delta=1)

    def test_zahl_lesen(self):
        self.assertEqual(messstellen.zahl_lesen(b"-426"), -426)
        self.assertEqual(messstellen.zahl_lesen(b'{"E320":{"Power":12}}', "E320.Power"), 12)
        with self.assertRaises(ValueError):
            messstellen.zahl_lesen(b'{"a":1}')
        with self.assertRaises(ValueError):
            messstellen.zahl_lesen(b"nan")

    def test_messwerte_und_alter(self):
        cfg = {"messstellen": messstellen.pruefen({"wp_innen": {"topic": "s/Power"}})[0],
               "heizung": messstellen.DEFAULT_HEIZUNG, "tarife": tarife.pruefen(None)[0]}
        mw = messstellen.Messwerte(lambda: cfg)
        self.assertIn("s/Power", mw.topics())
        self.assertIn("homematic/#", mw.topics())
        mw.on_message("s/Power", b"1234.5")
        self.assertEqual(mw.wert("wp_innen", 60), 1234.5)
        mw.on_message("s/Power", b"kaputt")           # unbrauchbar -> Zeitstempel bleibt
        self.assertEqual(mw.wert("wp_innen", 60), 1234.5)
        self.assertTrue(mw.roh("wp_innen")["fehler"])
        mw.werte["wp_innen"]["zeit"] -= 120
        self.assertIsNone(mw.wert("wp_innen", 60))

    def test_tarif_netto_und_summen(self):
        """Preisblatt: bis 31.12.2026 nur Summen brutto (9,13 ct, 7,08 €/Monat),
        ab 1.1.2027 Bestandteile netto, Netz-/Messentgelt je Monat."""
        import time as _t
        per = [{"ab": "", "modus": "summe", "arbeit_summe_ct": 9.13, "grund_summe_eur_monat": 7.08},
               {"ab": "2027-01-01", "angabe": "netto",
                "arbeit": {"stromsteuer": 2.05, "konzession": 0.11, "kwkg": 0, "stromnev": 2.027, "offshore": 0,
                           "netzentgelt": 3.36, "beschaffung": 2.008},
                "netz_eur_monat": 0, "mess_eur_monat": 2.366, "anbieter_eur_monat": 4.193}]
        t, f = tarife.pruefen({"haus": {"bestandteile": True, "mwst_pct": 19, "perioden": per}})
        self.assertEqual(f, [])
        h = t["haus"]
        dez = _t.mktime((2026, 12, 15, 12, 0, 0, 0, 0, -1))
        jan = _t.mktime((2027, 1, 15, 12, 0, 0, 0, 0, -1))
        p1, p2 = h["perioden"]
        self.assertAlmostEqual(tarife.summe_arbeit(p1, h), 9.13, places=4)
        self.assertAlmostEqual(tarife.grund_monat(p1, h), 7.08, places=4)
        self.assertAlmostEqual(tarife.summe_arbeit(p2, h), 11.37, places=2)    # 9,555 netto
        self.assertAlmostEqual(tarife.grund_monat(p2, h), 7.81, places=2)      # 6,559 netto
        self.assertAlmostEqual(tarife.preis(h, dez, lambda ts: 100.0)[0], 11.9 + 9.13, places=2)
        self.assertAlmostEqual(tarife.preis(h, jan, lambda ts: 100.0)[0], 11.9 + 9.555 * 1.19, places=2)
        self.assertAlmostEqual(tarife.grundpreis_tag(h, jan), 6.559 * 1.19 * 12 / 365, places=5)

    def test_tarif_bestandteile_mit_stichtag(self):
        import time as _t
        per = [{"ab": "", "arbeit": {"netzentgelt": 11.34, "konzession": 2.84, "stromsteuer": 2.44, "offshore": 1.12,
                                     "kwkg": 0.53, "stromnev": 1.855, "beschaffung": 2.15},
                "anbieter_eur_monat": 5.99, "netz_eur_jahr": 95.56, "mess_eur_jahr": 0},
               {"ab": "2027-01-01", "arbeit": {"netzentgelt": 9.98, "konzession": 2.84, "stromsteuer": 2.44,
                                               "offshore": 1.36, "kwkg": 0.54, "stromnev": 2.412, "beschaffung": 2.49},
                "anbieter_eur_monat": 5.99, "netz_eur_jahr": 99.90, "mess_eur_jahr": 0}]
        t, f = tarife.pruefen({"haus": {"bestandteile": True, "mwst_pct": 19, "perioden": list(reversed(per))}})
        self.assertEqual(f, [])
        self.assertEqual(t["haus"]["perioden"][0]["ab"], "")             # nach Stichtag sortiert
        dez = _t.mktime((2026, 12, 15, 12, 0, 0, 0, 0, -1))
        jan = _t.mktime((2027, 1, 15, 12, 0, 0, 0, 0, -1))
        self.assertAlmostEqual(tarife.preis(t["haus"], dez, lambda ts: 100.0)[0], 11.9 + 22.275, places=2)
        self.assertAlmostEqual(tarife.preis(t["haus"], jan, lambda ts: 100.0)[0], 11.9 + 22.062, places=2)
        self.assertAlmostEqual(tarife.grundpreis_tag(t["haus"], dez), (5.99 * 12 + 95.56) / 365, places=4)
        self.assertAlmostEqual(tarife.grundpreis_tage(t["haus"], ["2026-12-31", "2027-01-01"]),
                               (5.99 * 12 + 95.56) / 365 + (5.99 * 12 + 99.90) / 365, places=4)
        # ohne Bestandteile unverändert: (Börse + Aufschlag) × MwSt
        t2, _ = tarife.pruefen({"haus": {"aufschlag_ct": 20, "mwst_pct": 19, "perioden": per}})
        self.assertAlmostEqual(tarife.preis(t2["haus"], dez, lambda ts: 100.0)[0], 30 * 1.19, places=2)
        # fehlerhafte Eingaben
        _, f = tarife.pruefen({"haus": {"bestandteile": True, "perioden": [{"ab": "31.12.2026"}]}})
        self.assertTrue(any("Datum" in x for x in f))

    def test_eigene_diagramme(self):
        from energie import diagramme
        lst, f = diagramme.pruefen([{"titel": "Puffer", "bereich": "heizung", "einheit": "°C",
                                      "serien": [{"name": "oben", "topic": "puffer/oben", "json_pfad": "tC", "einheit": "K"},
                                                 {"name": "x", "topic": "a/#"}, {"name": "leer", "topic": ""}]},
                                     {"titel": "Solar", "bereich": "garten", "serien": []}])
        self.assertEqual(len(f), 1)                       # Wildcard abgelehnt
        self.assertEqual([d["id"] for d in lst], ["d1", "d2"])
        self.assertEqual(lst[1]["bereich"], "solar")
        self.assertEqual(len(lst[0]["serien"]), 1)
        cfg = {"diagramme": lst}
        import tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            sp = diagramme.DiagrammSpeicher(os.path.join(tmp, "d.json"), lambda: cfg)
            self.assertEqual(sp.topics(), ["puffer/oben"])
            t0 = (time.time() // 60) * 60 - 120
            sp.nachricht("puffer/oben", b'{"tC": 50}', t0 + 1)
            sp.nachricht("puffer/oben", b'{"tC": 52}', t0 + 30)
            sp.nachricht("puffer/oben", b'{"tC": 60}', t0 + 61)     # neue Minute schließt die alte ab
            d = sp.daten("heizung", 1)[0]
            self.assertEqual(d["serien"][0]["punkte"][0], [t0, 51.0])
            self.assertEqual(d["serien"][0]["aktuell"], 60)
            self.assertEqual(d["serien"][0]["einheit"], "K")         # eigene Einheit der Linie
            sp.speichern()
            sp2 = diagramme.DiagrammSpeicher(os.path.join(tmp, "d.json"), lambda: cfg)
            self.assertEqual(sp2.daten("heizung", 1)[0]["serien"][0]["punkte"][0], [t0, 51.0])
            self.assertEqual(sp.daten("solar", 24)[0]["titel"], "Solar")

    def test_rohrtemperaturen(self):
        m, f = messstellen.pruefen({"t_wp_vl": {"aktiv": True, "topic": "heiz/vl", "json_pfad": "tC", "offset": 0.5},
                                     "t_kw": {"aktiv": True, "topic": "heiz/kw", "offset": 99}})
        self.assertEqual(len(f), 1)                     # Korrektur außerhalb ±20 K
        self.assertEqual(m["t_kw"]["offset"], 0)
        self.assertEqual(len(messstellen.TEMPERATUREN), 7)
        cfg = {"messstellen": m, "heizung": messstellen.DEFAULT_HEIZUNG, "tarife": tarife.pruefen(None)[0]}
        mw = messstellen.Messwerte(lambda: cfg)
        mw.on_message("heiz/vl", b'{"tC": 34.2}')
        self.assertAlmostEqual(mw.wert("t_wp_vl", 60), 34.7)
        mw.on_message("heiz/kw", b"-12.5")              # unter null ist plausibel
        self.assertAlmostEqual(mw.wert("t_kw", 60), -12.5)
        mw.on_message("heiz/kw", b"850")                # Fühler defekt -> Fehler, alter Wert bleibt
        self.assertAlmostEqual(mw.wert("t_kw", 60), -12.5)
        self.assertIn("Temperatur", mw.roh("t_kw")["fehler"])
        # Temperaturfühler beeinflussen den Energiefluss nicht
        self.assertNotIn("t_wp_vl", messstellen.UNTER)

    def test_heizung_json_und_einzeln(self):
        h = messstellen.Heizung()
        h.nachricht("homematic", "homematic/keller/fbh/json",
                    b'{"name":"FBH","raum":"Keller","bad/ventil":40,"bad/ventiltemperatur":27.5,"ventil_3":10,"rssi_geraet":-60}')
        h.nachricht("homematic", "homematic/keller/thermo/json", b'{"name":"Thermo","temperatur":21}')
        h.nachricht("homematic", "homematic/og/fal/kueche/ventil", b"55")
        s = h.snapshot({"homematic/keller/fbh|bad": "Badezimmer"})
        self.assertEqual(len(s), 2)
        fbh = [g for g in s if g["name"] == "FBH"][0]
        self.assertEqual([z["name"] for z in fbh["zonen"]], ["Kanal 3", "Badezimmer"])
        self.assertEqual(fbh["mittel"], 25.0)
        og = [g for g in s if g["topic"] == "homematic/og/fal"][0]
        self.assertEqual(og["zonen"][0]["ventil"], 55)

    def test_heizung_namen_und_ausblenden(self):
        h = messstellen.Heizung()
        h.nachricht("homematic", "homematic/keller/fbh/json", b'{"name":"FBH","bad/ventil":40}')
        h.nachricht("homematic", "homematic/og/fbh2/json", b'{"name":"FBH2","ventil_1":20}')
        s = h.snapshot({"homematic/keller/fbh": "Fußbodenheizung EG"}, ["homematic/og/fbh2"])
        eg = [g for g in s if g["topic"] == "homematic/keller/fbh"][0]
        self.assertEqual(eg["name"], "Fußbodenheizung EG")
        self.assertEqual(eg["name_auto"], "FBH")
        self.assertFalse(eg["ausgeblendet"])
        self.assertTrue([g for g in s if g["topic"] == "homematic/og/fbh2"][0]["ausgeblendet"])
        cfg = messstellen.heizung_pruefen({"aktiv": True, "basis_topic": "homematic", "namen": {}, "aus": ["homematic/og/fbh2", 5]})[0]
        self.assertEqual(cfg["aus"], ["homematic/og/fbh2"])

    def test_heizung_eigene_topics(self):
        cfg_h, f = messstellen.heizung_pruefen({"aktiv": True, "basis_topic": "homematic", "regler": [
            {"name": "FBH EG", "topic": "homematic/technik/fbh-eg/json", "wohnung": "wohnung1"},
            {"name": "FBH OG", "topic": "/eigene/fbh-og/", "wohnung": "wohnung2"},
            {"name": "doppelt", "topic": "homematic/technik/fbh-eg"}, {"name": "leer", "topic": ""}]})
        self.assertEqual([r["topic"] for r in cfg_h["regler"]], ["homematic/technik/fbh-eg", "eigene/fbh-og"])
        self.assertEqual(len(f), 1)
        cfg = {"messstellen": messstellen.pruefen({})[0], "heizung": cfg_h, "tarife": tarife.pruefen(None)[0]}
        mw = messstellen.Messwerte(lambda: cfg)
        self.assertIn("eigene/fbh-og/#", mw.topics())
        self.assertNotIn("homematic/#", mw.topics())                 # keine automatische Erkennung mehr
        mw.on_message("homematic/technik/fbh-eg/json", b'{"ventil_1": 40, "ventil_2": 20}')
        mw.on_message("eigene/fbh-og/ventil_3", b"55")                  # Einzelwert unter eigenem Topic
        mw.on_message("homematic/anderes/fbh/json", b'{"ventil_1": 10}')   # nicht eingetragen -> ignoriert
        namen, wohnung = messstellen.regler_namen_wohnung(cfg_h)
        snap = {g["topic"]: g for g in mw.heizung.snapshot(namen, [], wohnung)}
        self.assertEqual(set(snap), {"homematic/technik/fbh-eg", "eigene/fbh-og"})
        self.assertEqual(snap["homematic/technik/fbh-eg"]["name"], "FBH EG")
        self.assertEqual(snap["eigene/fbh-og"]["wohnung"], "wohnung2")
        self.assertEqual(snap["eigene/fbh-og"]["zonen"][0]["ventil"], 55)

    def test_heizung_je_wohnung(self):
        h = messstellen.Heizung()
        h.nachricht("homematic", "homematic/eg/fbh/json", b'{"name":"FBH EG","ventil_1":40}')
        h.nachricht("homematic", "homematic/og/fbh/json", b'{"name":"FBH OG","ventil_1":20}')
        cfg = messstellen.heizung_pruefen({"wohnung": {"homematic/eg/fbh": "wohnung1", "homematic/og/fbh": "wohnung2",
                                                       "x/y": "garage"}})[0]
        self.assertEqual(cfg["wohnung"], {"homematic/eg/fbh": "wohnung1", "homematic/og/fbh": "wohnung2"})
        s = {g["topic"]: g["wohnung"] for g in h.snapshot(None, None, cfg["wohnung"])}
        self.assertEqual(s, {"homematic/eg/fbh": "wohnung1", "homematic/og/fbh": "wohnung2"})
        self.assertEqual(h.snapshot()[0]["wohnung"], "")


class BilanzTest(unittest.TestCase):
    def test_buchen_kosten_und_summe(self):
        with tempfile.TemporaryDirectory() as d:
            b = Bilanz(os.path.join(d, "tage.json"))
            m = {"netz_haus": {"haushalt": 1000}, "netz_wp": {"wp_aussen": 2000}, "pv": {"einspeisung": 500, "haushalt": 300}}
            jetzt = time.time()
            b.buchen(jetzt, 3600, m, {"haus": 30.0, "wp": 20.0}, 8.0, lambda s: "wp" if s.startswith("wp") else "haus")
            t = b.tag(time.strftime("%Y-%m-%d", time.localtime(jetzt)))
            self.assertAlmostEqual(t["kosten"]["haus"], 0.30)
            self.assertAlmostEqual(t["kosten"]["wp"], 0.40)
            self.assertAlmostEqual(t["erloes"], 0.04)
            self.assertAlmostEqual(t["v"]["haushalt"], 0.09)
            b.zaehlerstand(jetzt, "z1", 100.0, 50.0)
            b.zaehlerstand(jetzt, "z1", 101.5, 50.2)
            b.speichern()
            b2 = Bilanz(os.path.join(d, "tage.json"))
            s = summieren([x for _k, x in b2.tage_liste()])
            self.assertAlmostEqual(s["z"]["z1"]["bezug"], 1.5)
            self.assertAlmostEqual(s["netz"]["wp"], 2000)


if __name__ == "__main__":
    unittest.main()
