"""Tests für den Reiter „Diagramme“ (Import aus dem MQTT-Dashboard-MK4, Prüfung, Aufzeichnung)."""

import json
import os
import tempfile
import time
import unittest

from energie import reiter as R

MK4 = {
    "default_range_h": 6,
    "groups": [{"id": "grp_b", "name": "Keller", "color": "#4aa3ff", "order": 1},
               {"id": "grp_a", "name": "Wohnzimmer", "color": "#ff9142", "order": 0}],
    "charts": [
        {"id": "c_klima", "name": "Klima", "group_id": "grp_a", "order": 0, "height": "l", "unit": "°C",
         "y2_min": 0, "y2_max": 100, "stepped": False, "fill": True, "range_h": 12,
         "series": [{"topic": "wz/t", "label": "Temp", "color": "#ff9142", "unit": "", "axis": "auto"},
                    {"topic": "wz/h", "label": "Feuchte", "color": "#4aa3ff", "unit": "%", "axis": "right"}]},
        {"id": "c_licht", "name": "Licht", "group_id": "gibtsnicht", "order": 1, "height": "s", "stepped": True,
         "series": [{"topic": "wz/licht", "color": "#e8b23d"}]},
        {"id": "c_leer", "name": "ohne Topics", "series": []},
    ],
    "widgets": [{"id": "w1", "type": "switch"}, {"id": "w2", "type": "slider"}],
    "virtual_topics": [{"id": "vt1", "name": "virt/netz", "sources": ["pv", "last"], "formula": "max(0, b - a)", "unit": "W"}],
}


class ImportTest(unittest.TestCase):
    def test_mk4_import(self):
        roh, info = R.aus_mk4(json.loads(json.dumps(MK4)))
        self.assertEqual(info["format"], "MQTT-Dashboard-MK4")
        self.assertEqual(info["ignoriert"], 2)
        c, fehler = R.pruefen(roh)
        self.assertEqual(c["standard_h"], 6)
        self.assertEqual([g["id"] for g in c["gruppen"]], ["grp_a", "grp_b"])      # nach "order"
        self.assertEqual([d["id"] for d in c["diagramme"]], ["c_klima", "c_licht"])  # leeres Diagramm entfällt
        self.assertTrue(any("ohne Topics" in f for f in fehler))
        k = c["diagramme"][0]
        self.assertEqual((k["hoehe"], k["zeitraum_h"], k["fuellen"], k["y2_max"]), ("l", 12, True, 100.0))
        self.assertEqual(k["serien"][1]["achse"], "rechts")
        self.assertIsNone(c["diagramme"][1]["gruppe"])                            # unbekannte Gruppe
        self.assertTrue(c["diagramme"][1]["stufen"])
        self.assertEqual(c["virtuell"][0]["quellen"], ["pv", "last"])
        # nochmals prüfen ändert nichts (so läuft es beim Speichern)
        c2, f2 = R.pruefen(c)
        self.assertEqual(c, c2)
        self.assertEqual(f2, [])

    def test_export_round_trip(self):
        c, _ = R.pruefen(R.aus_mk4(MK4)[0])
        mk4 = R.nach_mk4(c)
        c2, _ = R.pruefen(R.aus_mk4(mk4)[0])
        c2["spalten"] = c["spalten"]
        self.assertEqual(c, c2)

    def test_v1_import(self):
        v1 = {"broker": {"ip": "x"}, "items": [
            {"id": "g1", "type": "group", "name": "Bad"},
            {"id": "ch1", "type": "chart", "name": "Temp", "group_id": "g1", "topics": {"bad/t": "hsl(120,70%,50%)"}},
            {"id": "b1", "type": "button", "topic": "x"}]}
        roh, info = R.aus_mk4(v1)
        c, _ = R.pruefen(roh)
        self.assertEqual(info["format"], "MQTT-Dashboard v1")
        self.assertEqual(c["diagramme"][0]["gruppe"], "g1")
        self.assertTrue(c["diagramme"][0]["serien"][0]["farbe"].startswith("#"))

    def test_kein_mk4(self):
        with self.assertRaises(ValueError):
            R.aus_mk4({"foo": 1})
        with self.assertRaises(ValueError):
            R.aus_mk4([1, 2])

    def test_anhaengen_neue_ids(self):
        c, _ = R.pruefen(R.aus_mk4(MK4)[0])
        z, fehler = R.pruefen(R.zusammenfuehren(c, json.loads(json.dumps(c))))
        self.assertEqual(len(z["diagramme"]), 4)
        self.assertEqual(len({d["id"] for d in z["diagramme"]}), 4)
        self.assertEqual(len(z["gruppen"]), 4)
        self.assertEqual(len(z["virtuell"]), 1)          # gleicher Name wird nicht doppelt angelegt
        # die kopierten Diagramme hängen an den kopierten Gruppen
        neu = z["diagramme"][2]
        self.assertIn(neu["gruppe"], {g["id"] for g in z["gruppen"][2:]})

    def test_formeln(self):
        code = R.formel_kompilieren("max(0, b - a) * 2", 2)
        self.assertEqual(R.formel_rechnen(code, [1, 4]), 6)
        for boese in ("__import__('os')", "a.__class__", "c + 1", "'x'", "a ** 1000"):
            with self.assertRaises(ValueError):
                R.formel_kompilieren(boese, 2)

    def test_pruefen_grenzen(self):
        roh = {"diagramme": [{"name": "x", "y_min": 5, "y_max": 1, "hoehe": "xl", "zeitraum_h": 5,
                              "serien": [{"topic": "a/#"}, {"topic": "a/b", "faktor": "0"}]}]}
        c, fehler = R.pruefen(roh)
        d = c["diagramme"][0]
        self.assertEqual((d["hoehe"], d["zeitraum_h"], d["y_min"]), ("m", None, None))
        self.assertEqual([s["topic"] for s in d["serien"]], ["a/b"])
        self.assertEqual(len(fehler), 3)
        self.assertEqual(R.pruefen(None)[0]["diagramme"], [])


class SpeicherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg, _ = R.pruefen(R.aus_mk4(MK4)[0])
        self.sp = R.ReiterSpeicher(os.path.join(self.tmp, "r.json"), lambda: self.cfg)

    def test_topics(self):
        self.assertEqual(self.sp.topics(), ["last", "pv", "wz/h", "wz/licht", "wz/t"])

    def test_aufzeichnung_und_dezimalkomma(self):
        t = (time.time() // 60) * 60 - 600
        self.sp.nachricht("wz/t", b"20", t)
        self.sp.nachricht("wz/t", b"22", t + 10)
        self.sp.nachricht("wz/t", b"21,5", t + 70)
        self.sp.nachricht("wz/h", b"{\"x\":1}", t + 70)
        d = {x["id"]: x for x in self.sp.daten(24)}
        s = d["c_klima"]["serien"]
        self.assertEqual(s[0]["punkte"], [[t, 21.0], [t + 60, 21.5]])
        self.assertEqual(s[0]["aktuell"], 21.5)
        self.assertIn("JSON", s[1]["fehler"])
        self.assertEqual(d["c_klima"]["stunden"], 12)          # eigener Zeitraum des Diagramms

    def test_stufen_letzter_wert(self):
        t = (time.time() // 60) * 60 - 600
        self.sp.nachricht("wz/licht", b"1", t)
        self.sp.nachricht("wz/licht", b"0", t + 30)
        d = {x["id"]: x for x in self.sp.daten(6)}
        self.assertEqual(d["c_licht"]["serien"][0]["punkte"], [[t, 0.0]])

    def test_virtuell(self):
        self.cfg["diagramme"][0]["serien"].append(
            {"topic": "virt/netz", "name": "", "farbe": "#b38cff", "einheit": "", "achse": "auto",
             "json_pfad": "", "faktor": 1})
        t = time.time()
        self.sp.nachricht("pv", b"300", t)
        d = self.sp.daten(6)[0]["serien"][2]
        self.assertTrue(d["virtuell"])
        self.assertIn("wartet", d["fehler"])
        self.sp.nachricht("last", b"500", t)
        d = self.sp.daten(6)[0]["serien"][2]
        self.assertEqual(d["aktuell"], 200.0)
        self.assertEqual(d["einheit"], "°C")    # Standard-Einheit des Diagramms vor Einheit des virtuellen Topics
        self.sp.nachricht("pv", b"900", t)
        self.assertEqual(self.sp.daten(6)[0]["serien"][2]["aktuell"], 0.0)

    def test_speichern_laden(self):
        t = (time.time() // 60) * 60 - 600
        self.sp.nachricht("wz/t", b"20", t)
        self.sp.nachricht("wz/t", b"21", t + 60)        # schließt die erste Minute ab
        self.sp.speichern()
        sp2 = R.ReiterSpeicher(self.sp.pfad, lambda: self.cfg)
        self.assertEqual(sp2.punkte["wz/t"], [[t, 20.0]])


if __name__ == "__main__":
    unittest.main()
