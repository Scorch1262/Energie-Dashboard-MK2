# Übergabe – Energie-Dashboard-MK2

Technische Notizen für die Weiterentwicklung. Nutzerdoku siehe `README.md`.

## Aufbau

| Datei | Inhalt |
|---|---|
| `app.py` | `APP_VERSION`, gemeinsame Konfiguration (`DEFAULT_CONFIG`, `validate`, eine `config.json`), Protokoll (Queue-Thread, `daten/protokoll.log`), Webserver mit Routing, Energie-APIs, Import, Windows (QuickEdit, Standby, Beenden-Handler), Watchdog |
| `solar/app_solar.py` | ehem. `app.py` des Huawei-Solar-Dashboards v1.5.3 als Bereich (Handler, Steuerung, Smart, Lastspitzen, MQTT-Auswahl) |
| `wp/app_wp.py` | ehem. `app.py` des Bosch-WP-Dashboards v1.1.0 als Bereich |
| `solar/*`, `wp/*` | unverändert übernommen; nur `webui.py` angepasst (Platzhalter `__BEREICHE__`, Broker-/Port-Felder ausgeblendet, Hinweise) |
| `energie/messstellen.py` | Messstellen-Definition, Prüfung, `Messwerte` (MQTT-Empfang, Alter), `Heizung` (HmIP-Bridge) |
| `energie/fluss.py` | Energiefluss – reine Funktion `berechnen(eingaenge)` |
| `energie/tarife.py` | Verträge, Prüfung, Preis je Zeitpunkt, Preiskurve |
| `energie/bilanz.py` | Tagesbilanzen (`tage.json`), `summieren`, Verlauf 72 h |
| `energie/dienst.py` | Thread „Energie“ (Takt 2 s): Eingänge sammeln → Fluss → buchen → Verlauf → MQTT |
| `energie/suche.py` | Topic-Suche (eigene kurze Verbindung, `#`) |
| `energie/reiter.py` | Reiter Diagramme: Prüfung, Import/Export MK4 (`aus_mk4`, `nach_mk4`, `zusammenfuehren`), sichere Formeln, `ReiterSpeicher` |
| `energie/webui.py` | Hauptseite; CSS wird aus `solar/webui.py` übernommen, damit alles gleich aussieht |

## Bereiche im Hauptprogramm

- Jeder Bereich behält seine **Einstellungs-„Ansicht“** in der alten Form (`{"web", "gateway", "mqtt"}` bzw. `{"web", "wechselrichter", …}`). `ansicht(master)` baut sie aus der gemeinsamen Konfiguration, `abschnitt(cfg, master)` schreibt zurück. Broker (`host`, `port`, `benutzer`, `passwort`), `client_id` (+`-solar`/`-wp`), `web.port` und `system` kommen immer aus dem Hauptprogramm; Speichern aus einem Bereich kann sie nicht ändern. `mqtt.aktiv` der Ansicht = Broker aktiv UND `abschnitt.mqtt.senden`.
- Nach Änderungen der gemeinsamen Einstellungen ruft `app.py` `master_geaendert()` der Bereiche auf (Ansicht neu, MQTT neu verbinden). Nach einem Import `neu_laden()`.
- **Einbettung (ab 1.2.0)**: Die Energie-Seite zeigt Solar und Wärmepumpe als `<iframe class="ebf">` (`/solar/?eingebettet=1&teil=anzeige|einstellungen&id=…`). `EINBETTEN` (energie/webui.py, Platzhalter `__EINBETTEN__` in den Bereichsseiten) blendet Kopfzeile/Einstellungs-Reiter aus, setzt `<base target=_top>`, meldet die Höhe per `postMessage({ed_hoehe})` und positioniert Dialoge nach `{ed_sicht}` der Elternseite. iframes werden nur geladen, solange sie sichtbar sind.
- **Webserver**: `/solar/…` und `/wp/…` werden an den Handler des Bereichs „ausgeliehen“ (`Handler._ausleihen`: Instanz per `__new__`, `__dict__` der Verbindung übernehmen, Pfad ohne Präfix). Die Seiten nutzen relative URLs (`api/data`), deshalb funktionieren sie unverändert unter dem Präfix. `/solar` → 301 auf `/solar/`.
- CSRF: Hauptprogramm und Solar verlangen `Content-Type: application/json` und passenden `Origin`; Wärmepumpe wie bisher nur `Origin`.
- Drei MQTT-Verbindungen zum selben Broker: Solar (Senden + Verbraucher-Sensoren für Lastspitzen), Wärmepumpe (nur Senden), Energie (Senden + alle Messstellen, `homematic/#`). Die bisherigen Topics `huawei_solar/…` und `bosch_wp/…` bleiben gleich.

## Energiefluss (`energie/fluss.py`)

- Vorrang der Quellen: WP = Shelly innen+außen → Zähler WP-Zweig → einer der Shellys → Gateway. Solar = Wechselrichter (Modbus) → Shelly Solaranlage. Netz = Zähler Rolle „netz“ → WP-Zweig − Huawei-Zähler → WP-Zweig + Zähler „haus“.
- `werte.wp` = ganzer WP-Zähler-Zweig, `werte.waermepumpe` = nur WP (innen+außen bzw. Ersatz). Unterzähler mit `zweig: wp` sind parallel zur WP am WP-Zähler (Schema: senkrechter Abzweig am Verteilpunkt hinter Z2).
- Heizung: `energie.heizung.namen` (Schlüssel Aktor-Topic bzw. `Topic|Zone`), `energie.heizung.aus` (Liste ausgeblendeter Aktor-Topics), `energie.heizung.wohnung` ({Aktor-Topic: "wohnung1"|"wohnung2"}); `Heizung.snapshot(namen, aus, wohnung)` liefert `name`, `name_auto`, `ausgeblendet`, `wohnung`.
- Abfrage der Seite (`poll`): höchstens eine gleichzeitig; hängt eine länger als 6 s, wird sie per Zeitstempel abgelöst (Timer allein reichen nicht, Browser halten sie im Hintergrund an). Sofortige Abfrage bei Ansichtswechsel auf Übersicht, `visibilitychange`, `pageshow`, `focus`. Sankey wird in beiden Modi bei jeder Abfrage gezeichnet.
- Haushalt per Bilanz `wr + netz − wp_zweig`. Negativ → 0, der fehlende Rest erscheint als Quelle „unbekannt“; überzählige Quellen als Senke „differenz“; beides als `abweichung`.
- Kaskade: `netz_wp = min(wp_zweig, bezug)`, Rest `netz_haus`. Danach Prioritäten (siehe Docstring). Innerhalb der Zweige anteilige Aufteilung auf Unterzähler/Shellys.
- Test `test_zufall_bilanz_stimmt_immer` (20 000 Fälle): keine negativen Flüsse, Quellen = Senken, Netz speist nie ein, WP-Tarif nie mehr als WP-Zweig.

## Bilanz

- Buchung je Takt (`dt ≤ 30 s`, größere Lücken werden nicht gebucht). Je Tag: `e` (Wh je `quelle>senke`), `k` (€ Netzkosten je Senke), `v` (€ vermieden), `netz`, `kosten`, `einsp_wh`, `erloes`, `preis_sum` (für Ø-Preis), `z` (Zählerstände `b0/b/e0/e`).
- Speichern alle 5 min und beim Beenden/Schließen des Fensters.

## Entscheidungen

- Port **8100** (8000, 8080–8083, 8085–8099, 5000–5003 belegt; 8084/8095 der Vorgänger sind während des Umstiegs evtl. noch belegt).
- Bereichsoberflächen werden nicht neu geschrieben, sondern eingebettet – die getesteten Sicherheitsabläufe bleiben unangetastet.
- Import setzt Solar-Steuerung immer in den sicheren Zustand (gesperrt, Probebetrieb) und verlangt die aktuelle PIN, wenn eine gesetzt ist.
- Ein leerer Vertragsname wird abgelehnt (kein stilles Zurücksetzen).

## Offen / nicht am echten Gerät geprüft

- Getestet mit Huawei- und K40-Simulator, Mini-Broker, Messstellen-Simulator und im Browser (Desktop, iPhone-Größe). Echte Geräte standen nicht zur Verfügung.
- Vorzeichen des Shelly an der Solaranlage (Faktor ggf. −1; die Seite weist darauf hin).
- Rollen von Z1/Z2 im echten Zählerschrank (Standard: Z1 Netzanschluss, Z2 Wärmepumpe).
- Abrechnung der Netzbetreiber bei Messkonzept 8 kann von der augenblicksgenauen Kaskaden-Rechnung abweichen.
- Netzquelle (`energie.netz_quelle`, Standard `huawei`): Netz = WP-Zweig − Huawei-Zähler, solange WR + Zähler per Modbus frisch sind (alles aus einem Modbus-Abruf, deckungsgleich mit Reiter Solar); sonst bzw. bei `z1` der Zähler am Netzanschluss. `werte` enthält zusätzlich `netz_z1`, `solar_shelly`, `huawei_netz`, `haus_huawei` für den Abgleich im Reiter Solar.
- Unter-Messstellen: Liste `MS.UNTER` (Wohnungen, Ladepunkte, Klima, Waschmaschinen, Trockner, E-Fahrräder). Felder `teil_von` ("", "wohnung1", "wohnung2") und `gruppe`. `MS.effektiver_zweig()` (Vertrag folgt der Wohnung), `MS.eltern()`, `MS.gruppe_von()`. fluss: Eingang `unter[].in` → Wert wird von der Wohnung abgezogen. `/api/data` liefert `eltern` und `gruppen`; `/api/monate` je Monat `gruppen` {Name: kwh, kosten, eigen_pct, senken}.
- Verlauf: Spalten 7/8 (Preise) werden im Diagramm auf einer dritten Achse (`series.p`) gezeichnet.
- Rohrtemperaturen: Messstellen-Art `temp` (`MS.TEMPERATUREN`: t_wp_vl, t_wp_rl, t_hz_vl, t_hz_rl, t_zirk, t_kw, t_ww) mit Feld `offset`; `_abos()` liefert 5-Tupel (… , offset), bei Temperatur Plausibilität −40…130 °C statt Leistungsgrenze. `Host.rohr_temperaturen()` → `/wp/api/data` Feld `rohre`; wp/webui.py `renderRohre()` zeichnet die Werte an den Leitungen (Positionen in `ROHR_POS`). Keine Wirkung auf Energiefluss/Bilanz.
- Eigene Diagramme: `energie/diagramme.py` (pruefen, DiagrammSpeicher – Minutenmittel 72 h, hängt an `Messwerte.diagramme`, Topics über `Messwerte.topics()`), `energie/diagramme_ui.py` (Baustein für die Unterseiten, Platzhalter `__DIAGRAMME__` in solar/webui.py und wp/webui.py, ersetzt über `Host.diagramme_ui()`).
- Tarife: `bestandteile` + `perioden` [{ab, arbeit{…}, anbieter_eur_monat, netz_eur_jahr, mess_eur_jahr}]; `tarife.periode(t, ts)`, `endpreis_dynamisch(eur_mwh, t, ts)`, `grundpreis_tag(t, ts)`, `grundpreis_tage(t, keys)`; Zeiträume liefern `tag_keys`.
- Fußbodenheizung: `heizung.regler` (eigene Topics) hat Vorrang vor `basis_topic`; `MS.regler_topic()`, `MS.regler_namen_wohnung()`; `Heizung.nachricht(basis, topic, payload, zwingen)` mit leerer Basis möglich; `app._hz_snapshot()` liefert bei eigenen Topics nur diese Regler (Platzhalter `wartet`).
- Eigene Messstellen: feste Plätze `MS.FREI` (frei1…frei12, Art `unter`, Teil von UNTER/GRUPPIERBAR); in der Oberfläche nur sichtbar, wenn belegt (aktiv, Topic oder eigener Name). „Strang“-Auswahl setzt die versteckten Felder `zweig`/`teil_von`.
- Reiter Diagramme (ab 2.0.0): Konfiguration `energie.reiter` {spalten, standard_h, gruppen[{id,name,farbe}], diagramme[{id,name,gruppe,hoehe s/m/l,einheit,y_min,y_max,y2_min,y2_max,stufen,fuellen,zeitraum_h,serien[{topic,name,farbe,einheit,achse auto/links/rechts,json_pfad,faktor}]}], virtuell[{id,name,quellen,formel,einheit}]}. Feldnamen deutsch; `reiter.aus_mk4()` übersetzt aus MK4 (`charts/groups/virtual_topics`, auch v1 `items`), `nach_mk4()` zurück. `ReiterSpeicher` hängt an `Messwerte.reiter` (Topics über `Messwerte.topics()`), Schlüssel je Topic (+`|pfad|faktor`, +`|stufe` bei Stufen-Diagrammen: letzter Wert je Minute). Virtuelle Topics werden bei jeder Nachricht eines Quell-Topics neu gerechnet (Tiefe ≤ 4) und wie eine Nachricht unter ihrem Namen behandelt. APIs: `GET /api/reiter?stunden=` (Konfiguration + Daten, je Serie höchstens 900 Punkte), `GET /api/reiter/export`, `POST /api/reiter` {reiter}, `POST /api/reiter/import` {datei, modus ersetzen|anhaengen}. Oberfläche: `rd…`-Funktionen in energie/webui.py, Zeichnen nach dem Vorbild von MK4 `drawChart` (Achsen L/R, Stufen, Füllung).
- Zeiträume: alle Verläufe 1/6/12/24/48/72 h. Aufbewahrung: Solar `History.MAX_POINTS` 72 h, `lastspitze.VERLAUF_DAUER_S` 72 h, `wp.abfrage.Verlauf` 72 h, Energie `VERLAUF_STUNDEN` 72.
- Tarif-Zeiträume (ab 2.1.0): zusätzlich `angabe` (brutto|netto, netto × (1+MwSt)), `modus` (einzeln|summe mit `arbeit_summe_ct`, `grund_summe_eur_monat`), Grundpreis-Schlüssel `netz_eur_monat`/`mess_eur_monat` neben `…_jahr`. Rechnen nur über `tarife.summe_arbeit(p, t)` und `tarife.grund_monat(p, t)` (beide brutto).
