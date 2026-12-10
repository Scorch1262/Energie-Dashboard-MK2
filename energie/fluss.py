"""Energiefluss: Woher kommt der Strom, wohin fließt er? (reine Berechnung, ohne Seiteneffekte)

Aufbau im Haus (Messkonzept 8, Kaskade):

    Netz ── Z1 ──┬── Z2 ──┬── Wärmepumpe innen / außen
                 │       └── ggf. weitere Verbraucher am WP-Zähler (parallel zur WP)
                 │
                 └── Huawei-Zähler ── Hausverteilung ── Haushalt, Wohnung 1/2, Ladepunkte
                                           └── Wechselrichter (PV + Akku)

Physik an der Verzweigung hinter Z1: Der Netzbezug fließt zuerst in den Wärmepumpen-Zweig;
der Haushaltszweig bezieht nur dann aus dem Netz, wenn er selbst nichts abgibt. Deshalb
    Netzbezug für den WP-Tarif       = min(Leistung WP-Zweig, Netzbezug gesamt)
    Netzbezug für den Haushalts-Tarif = Rest
Gibt der Haushaltszweig Strom ab (PV/Akku), fließt er zuerst in die Wärmepumpe, der Rest ins Netz.

Aufteilung der Quellen auf die Verbraucher (je Augenblick):
    PV   -> Haushalt, Wärmepumpe, Akku laden, Wandlungsverluste, Einspeisung
    Akku -> Haushalt, Wärmepumpe, Wandlungsverluste, Einspeisung
    Netz (Haushalts-Tarif) -> Haushalt, Akku laden (Netzladung), Verluste
    Netz (WP-Tarif)        -> Wärmepumpen-Zweig
Innerhalb eines Zweigs erhalten alle Verbraucher denselben Quellen-Mix (anteilig).

Vorzeichen der Eingänge: Leistung in W, None = unbekannt.
    pv           PV-Eingangsleistung (DC) laut Wechselrichter
    akku         Akkuleistung, + = laden
    wr           Wechselrichter-Wirkleistung (AC), + = Abgabe ins Hausnetz
    huawei_netz  Huawei-Zähler (Haushaltszweig), + = Abgabe (Richtung Netz/WP)
    solar_shelly Shelly an der Zuleitung der Solaranlage, + = Erzeugung (Ersatz, wenn der WR fehlt;
                 sonst Gegenprobe zur Wirkleistung des Wechselrichters)
    wp_innen, wp_aussen   Shelly-Messungen der Wärmepumpe
    wp_z2        Zähler des WP-Zweigs (Rolle „wp“), + = Bezug
    wp_gateway   el. Leistung laut Bosch-Gateway (Verdichter + Heizstab)
    netz_z1      Zähler am Netzanschluss (Rolle „netz“), + = Bezug
    haus_z       Zähler des Haushaltszweigs (Rolle „haus“), + = Bezug
    unter        [{"id", "zweig": "haus"|"wp", "w", "in"}] weitere Verbraucher (Wohnungen, Ladepunkte,
                 Klima, Waschmaschinen, Trockner, E-Fahrräder); "in" = Wohnung, hinter deren Unterzähler
                 das Gerät hängt – sein Verbrauch wird dort abgezogen (keine Doppelzählung)
    netz_quelle  "huawei" (Standard): Netz = WP-Zweig − Huawei-Zähler, solange der Wechselrichter samt
                 Zähler verbunden ist. PV, Akku, Wechselrichter und Huawei-Zähler stammen dann aus
                 demselben Modbus-Abruf – Haushalt, Akku und PV passen genau zum Reiter Solar.
                 "z1": Netz immer vom Zähler am Netzanschluss (wenn vorhanden).
"""

QUELLEN = ("pv", "akku", "netz_haus", "netz_wp", "unbekannt")
SENKEN_FEST = ("haushalt", "wp_innen", "wp_aussen", "wp", "akku", "einspeisung", "verluste", "differenz")


def _pos(x):
    return max(0.0, float(x)) if x is not None else 0.0


def _num(x):
    return x is not None and not isinstance(x, bool)


def berechnen(e):
    g = lambda k: e.get(k) if _num(e.get(k)) else None   # noqa: E731
    hinweise = []
    herkunft = {}

    unter = [u for u in (e.get("unter") or []) if isinstance(u, dict) and u.get("id")]
    unter_wp = {u["id"]: _pos(u.get("w")) for u in unter if u.get("zweig") == "wp" and _num(u.get("w"))}
    unter_haus = {u["id"]: _pos(u.get("w")) for u in unter if u.get("zweig") != "wp" and _num(u.get("w"))}
    for u in unter:
        if not _num(u.get("w")):
            hinweise.append(f"{u.get('name') or u['id']}: kein aktueller Wert")
    # Geräte, die hinter dem Unterzähler einer Wohnung hängen, vom Wert der Wohnung abziehen
    for d in (unter_haus, unter_wp):
        for eltern_id in {u.get("in") for u in unter if u.get("in")}:
            if eltern_id not in d:
                continue
            kinder = [u["id"] for u in unter if u.get("in") == eltern_id and u["id"] in d]
            s_k = sum(d[k] for k in kinder)
            if s_k > d[eltern_id] + 100:
                namen = {u["id"]: u.get("name") or u["id"] for u in unter}
                hinweise.append(f"Geräte in {namen.get(eltern_id, eltern_id)} zeigen mehr als deren Zähler")
            if s_k > d[eltern_id] and s_k > 0:
                f = d[eltern_id] / s_k
                for k in kinder:
                    d[k] *= f
                d[eltern_id] = 0.0
            else:
                d[eltern_id] -= s_k

    # ---------------------------------------------------------------- Wärmepumpen-Zweig
    wi, wa, z2, gw = g("wp_innen"), g("wp_aussen"), g("wp_z2"), g("wp_gateway")
    teile = {}
    wp_zweig = None
    if wi is not None and wa is not None:
        teile = {"wp_innen": _pos(wi), "wp_aussen": _pos(wa)}
        herkunft["wp"] = "Shelly innen + außen"
    elif z2 is not None:
        wp_zweig = _pos(z2)
        teile = {"wp": max(0.0, wp_zweig - sum(unter_wp.values()))}
        herkunft["wp"] = "Zähler des WP-Zweigs"
    elif wi is not None or wa is not None:
        teile = {"wp_innen": _pos(wi)} if wi is not None else {"wp_aussen": _pos(wa)}
        herkunft["wp"] = "nur " + ("Shelly innen" if wi is not None else "Shelly außen")
        hinweise.append("Wärmepumpe: nur eine der beiden Messstellen liefert Werte")
    elif gw is not None:
        teile = {"wp": _pos(gw)}
        herkunft["wp"] = "Bosch-Gateway (Verdichter + Heizstab)"
        hinweise.append("Wärmepumpe: Leistung nur laut Gateway (ohne Pumpen/Regelung)")
    else:
        herkunft["wp"] = "unbekannt"
        hinweise.append("Wärmepumpe: keine Leistungsmessung verfügbar")
    if wp_zweig is None:
        wp_zweig = sum(teile.values()) + sum(unter_wp.values())

    # ---------------------------------------------------------------- Solaranlage
    pv, akku, wr, hn = g("pv"), g("akku"), g("wr"), g("huawei_netz")
    pv_dc = lad = ent = verl = 0.0
    wr_ac = None
    if pv is not None and wr is not None:
        pv_dc = _pos(pv)
        a = akku if akku is not None else 0.0
        lad, ent = _pos(a), _pos(-a)
        wr_ac = float(wr)
        verl = max(0.0, pv_dc + ent - lad - wr_ac)
        herkunft["solar"] = "Wechselrichter (Modbus)"
    elif g("solar_shelly") is not None:
        s = float(g("solar_shelly"))
        pv_dc, lad, wr_ac = _pos(s), _pos(-s), s
        herkunft["solar"] = "Shelly Solaranlage (PV und Akku nicht getrennt)"
        hinweise.append("Solaranlage: Wechselrichter nicht verbunden – Werte vom Shelly, Akku nicht unterscheidbar")
    else:
        herkunft["solar"] = "unbekannt"
        hinweise.append("Solaranlage: keine Werte")

    # Shelly der Solaranlage als Gegenprobe zum Wechselrichter
    sh = g("solar_shelly")
    if sh is not None and wr_ac is not None and herkunft.get("solar") == "Wechselrichter (Modbus)":
        if abs(float(sh) - wr_ac) > max(150.0, 0.15 * max(abs(wr_ac), abs(float(sh)))):
            hinweise.append(f"Shelly Solaranlage {float(sh):.0f} W, Wechselrichter laut Modbus {wr_ac:.0f} W "
                            "(Abfrageintervall des Wechselrichters oder Messort prüfen)")

    # ---------------------------------------------------------------- Netz (Z1)
    netz = None
    z1 = g("netz_z1")
    if e.get("netz_quelle", "huawei") != "z1" and hn is not None and herkunft.get("solar") == "Wechselrichter (Modbus)":
        # Haushaltszweig aus demselben Modbus-Abruf wie PV/Akku/Wechselrichter -> wie Reiter Solar
        netz = wp_zweig - float(hn)
        herkunft["netz"] = "berechnet: WP-Zweig − Huawei-Zähler (Messzeitpunkt wie Reiter Solar)"
        if z1 is not None and abs(float(z1) - netz) > max(500.0, 0.3 * max(abs(netz), abs(float(z1)))):
            hinweise.append(f"Zähler am Netzanschluss {float(z1):.0f} W, berechnet {netz:.0f} W "
                            "(unterschiedliche Messzeitpunkte oder Vorzeichen prüfen)")
    elif z1 is not None:
        netz = float(z1)
        herkunft["netz"] = "Zähler am Netzanschluss"
    elif hn is not None:
        netz = wp_zweig - float(hn)
        herkunft["netz"] = "berechnet: WP-Zweig + Huawei-Zähler"
    elif g("haus_z") is not None:
        netz = wp_zweig + float(g("haus_z"))
        herkunft["netz"] = "berechnet: WP-Zweig + Zähler Haushaltszweig"
    else:
        herkunft["netz"] = "unbekannt"
        hinweise.append("Netz: weder Zähler noch Huawei-Zähler verfügbar")

    # ---------------------------------------------------------------- Haushalt (Bilanz)
    abweichung = 0.0
    haus = None
    if wr_ac is not None and netz is not None:
        haus = wr_ac + netz - wp_zweig
        herkunft["haushalt"] = "Bilanz: Solaranlage + Netz − WP-Zweig"
    elif hn is not None and wr_ac is not None:
        haus = wr_ac - float(hn)
        herkunft["haushalt"] = "Huawei: Wechselrichter − Zähler"
    elif netz is not None:
        haus = netz - wp_zweig
        herkunft["haushalt"] = "Bilanz: Netz − WP-Zweig (ohne Solaranlage)"
    else:
        herkunft["haushalt"] = "unbekannt"
    if haus is None:
        haus = sum(unter_haus.values())
    if haus < 0:
        # Messungen passen nicht zusammen (z. B. unterschiedliche Zeitpunkte): die WP verbraucht
        # laut Messung mehr, als Netz und Solaranlage liefern -> Rest kommt aus „unbekannt“
        haus = 0.0

    bezug = _pos(netz) if netz is not None else 0.0
    einsp = _pos(-netz) if netz is not None else 0.0

    # ---------------------------------------------------------------- Aufteilung
    rest = {"haus": haus, "wp": wp_zweig, "akku": lad, "einspeisung": einsp, "verluste": verl}
    roh = {}

    def geben(quelle, menge, ziele):
        for z in ziele:
            if menge <= 1e-9:
                break
            x = min(menge, rest[z])
            if x > 0:
                roh[(quelle, z)] = roh.get((quelle, z), 0.0) + x
                rest[z] -= x
                menge -= x
        return menge

    netz_wp = min(wp_zweig, bezug)
    netz_haus = bezug - netz_wp
    uebrig = {
        "netz_wp": geben("netz_wp", netz_wp, ["wp"]),
        "pv": geben("pv", pv_dc, ["haus", "wp", "akku", "verluste", "einspeisung"]),
    }
    uebrig["akku"] = geben("akku", ent, ["haus", "wp", "verluste", "einspeisung"])
    uebrig["netz_haus"] = geben("netz_haus", netz_haus, ["haus", "akku", "verluste", "wp"])
    # nicht gedeckte Verbraucher -> Quelle „unbekannt“
    fehlend = 0.0
    for z in ("haus", "wp", "akku", "verluste", "einspeisung"):
        if rest[z] > 1e-6:
            roh[("unbekannt", z)] = rest[z]
            fehlend += rest[z]
            rest[z] = 0.0
    # nicht verteilte Quellen -> Senke „differenz“
    zuviel = 0.0
    for q, v in uebrig.items():
        if v > 1e-6:
            roh[(q, "differenz")] = v
            zuviel += v
    abweichung = max(fehlend, zuviel)
    if abweichung > 200:
        hinweise.append(f"Messungen weichen um {abweichung:.0f} W voneinander ab (unterschiedliche Messzeitpunkte?)")

    # ---------------------------------------------------------------- Zweige aufteilen
    haus_teile = dict(unter_haus)
    s_unter = sum(unter_haus.values())
    if s_unter > haus + 1e-6:
        if s_unter > haus + 100:
            hinweise.append("Unterzähler im Haushalt zeigen mehr als der Haushalt insgesamt")
        f = haus / s_unter if s_unter > 0 else 0.0
        haus_teile = {k: v * f for k, v in unter_haus.items()}
        haus_teile["haushalt"] = 0.0
    else:
        haus_teile["haushalt"] = haus - s_unter
    wp_teile = dict(teile)
    wp_teile.update(unter_wp)

    def verteilen(gesamt_key, teile_dict, summe):
        out = {}
        for (q, z), v in roh.items():
            if z != gesamt_key:
                continue
            if summe <= 1e-9:
                k = next(iter(teile_dict), "haushalt" if gesamt_key == "haus" else "wp")
                out[(q, k)] = out.get((q, k), 0.0) + v
                continue
            for k, w in teile_dict.items():
                if w > 0:
                    out[(q, k)] = out.get((q, k), 0.0) + v * w / summe
        return out

    matrix = {}
    for (q, z), v in roh.items():
        if z in ("haus", "wp"):
            continue
        matrix[(q, z)] = v
    for d in (verteilen("haus", haus_teile, sum(haus_teile.values())),
              verteilen("wp", wp_teile, sum(wp_teile.values()))):
        for k, v in d.items():
            matrix[k] = matrix.get(k, 0.0) + v

    m_out = {}
    for (q, z), v in matrix.items():
        if v >= 0.05:
            m_out.setdefault(q, {})[z] = round(v, 1)
    senken = {}
    for z, w in list(haus_teile.items()) + list(wp_teile.items()):
        senken[z] = round(w, 1)
    senken.update(akku=round(lad, 1), einspeisung=round(einsp, 1), verluste=round(verl, 1),
                  differenz=round(zuviel, 1))
    quellen = {"pv": round(pv_dc, 1), "akku": round(ent, 1), "netz_haus": round(netz_haus, 1),
               "netz_wp": round(netz_wp, 1), "unbekannt": round(fehlend, 1)}

    verbrauch = haus + wp_zweig
    autarkie = round(100.0 * (1 - bezug / (verbrauch + lad)), 1) if verbrauch + lad > 50 else None
    if autarkie is not None:
        autarkie = max(0.0, min(100.0, autarkie))
    eigen = round(100.0 * max(0.0, pv_dc - einsp) / pv_dc, 1) if pv_dc > 50 else None
    return {
        "matrix": m_out, "senken": senken, "quellen": quellen,
        "werte": {"pv": round(pv_dc, 1), "akku": round(lad - ent, 1), "wr": None if wr_ac is None else round(wr_ac, 1),
                  "netz": None if netz is None else round(netz, 1), "bezug": round(bezug, 1),
                  "einspeisung": round(einsp, 1), "haus": round(haus, 1), "wp": round(wp_zweig, 1),
                  "verbrauch": round(verbrauch, 1), "autarkie_pct": autarkie, "eigenverbrauch_pct": eigen,
                  "waermepumpe": round(sum(teile.values()), 1),
                  "verluste": round(verl, 1), "abweichung": round(abweichung, 1),
                  # Werte genau wie im Reiter Solar (Sicht des Wechselrichters / Huawei-Zählers)
                  "netz_z1": None if z1 is None else round(float(z1), 1),
                  "solar_shelly": None if sh is None else round(float(sh), 1),
                  "huawei_netz": None if hn is None else round(float(hn), 1),
                  "haus_huawei": None if hn is None or wr_ac is None else round(max(wr_ac - float(hn), 0.0), 1)},
        "herkunft": herkunft, "hinweise": hinweise,
        "vollstaendig": netz is not None and herkunft.get("solar") != "unbekannt" and herkunft.get("wp") != "unbekannt",
    }


def anteile(matrix, senke):
    """Quellen-Anteile (in %) einer Senke, z. B. Wärmepumpe: {"pv": 40, "netz_wp": 60}."""
    werte = {q: z.get(senke, 0.0) for q, z in matrix.items()}
    s = sum(werte.values())
    if s <= 0:
        return {}
    return {q: round(100.0 * v / s, 1) for q, v in werte.items() if v > 0}
