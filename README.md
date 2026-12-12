# Energie-Dashboard-MK2

**Ein Programm für die ganze Haus-Energie.** Es ersetzt das *Bosch-WP-Dashboard-MK1* und das *Huawei-Solar-Dashboard-MK1* und führt alles auf einer Webseite im Heimnetz zusammen:

- **Solaranlage** – Huawei SUN2000 mit LUNA2000-Speicher, direkt per Modbus TCP. Alle Funktionen und Sicherheitsfunktionen des Huawei-Solar-Dashboards: Steuerung mit PIN und Anlagen-Bestätigung, Smart-Laden nach Börsenpreis und PV-Prognose, Schnellaktion, Lastspitzen abfangen, Verlauf, MQTT-Auswahl je Wert.
- **Wärmepumpe** – Bosch über die *K 40 RF Local API* des Connect-Key, nur lesend. Alle Funktionen des Bosch-WP-Dashboards: Erkennung, alle Werte, Anlagenschema, Arbeitszahlen/JAZ, Token-Verwaltung, MQTT-Auswahl je Wert.
- **Messstellen per MQTT** – Shelly an Wärmepumpe innen, Wärmepumpe außen und Solaranlage inkl. Speicher, Zähler **Z1** und **Z2** (Messkonzept 8) mit IR-Auslesemodul, Fußbodenheizung (Homematic IP über die HmIP-MQTT-Bridge). Vorbereitet: Unterzähler der **zwei Wohnungen**, **zwei E-Auto-Ladepunkte** und **zwei Klimaanlagen**.
- **Energiefluss** – wohin welcher Strom fließt und in welchem Bereich was verbraucht wird: Sankey-Diagramm „woher → wohin“, Anlagenschema mit Zählerkaskade, Herkunft je Bereich (PV / Speicher / Netz je Vertrag).
- **Zwei dynamische Stromverträge** mit eigenen Namen (z. B. „Tibber“ für den Haushalt, „SimplyGreen“ für die Wärmepumpe), Preisverlauf heute/morgen, Kosten je Vertrag und je Bereich, **Monatsübersicht je Anbieter** (bezogene kWh und errechnete Kosten), Einspeiseerlös, vermiedene Kosten.

Nur Python-Standardbibliothek – läuft als Windows-exe, unter Linux, auf dem Raspberry Pi und auf OpenWrt-Routern (z. B. GL.iNet Brume 2).

![Übersicht](docs/screenshot-uebersicht.png)

## Inhalt

- [Seiten](#seiten)
- [Installation](#installation)
- [Erste Schritte](#erste-schritte)
- [Umstieg von den bisherigen Programmen](#umstieg-von-den-bisherigen-programmen)
- [Messstellen](#messstellen)
- [Energiefluss – so wird gerechnet](#energiefluss--so-wird-gerechnet)
- [Stromverträge und Kosten](#stromverträge-und-kosten)
- [MQTT](#mqtt)
- [Sicherheit](#sicherheit)
- [Konfiguration](#konfiguration)
- [Simulatoren und Tests](#simulatoren-und-tests)
- [exe bauen](#exe-bauen)

## Seiten

Alles läuft über **einen** Port (Standard **8100**) auf einer Seite mit fünf Reitern:

| Reiter | Inhalt |
|---|---|
| **Übersicht** | Kennzahlen, Energiefluss „woher → wohin“ (jetzt/heute), Verlauf mit Strompreisen beider Verträge; Anlagenschema mit beiden Stromanbietern (aktueller Bezug und Preis je Vertrag) und Z1/Z2 über dem Energiefluss (überlappungsfrei, Höhe passt sich an); unter dem Energiefluss der Anteil der Solaranlage (PV): Abgabe, wohin der PV-Strom geht, wie viel des Verbrauchs aus PV gedeckt wird, Bereiche mit Herkunft des Stroms, Verlauf bis 72 h, Herkunft der Werte, Automatik-Status |
| **Kosten** | beide Verträge (Preis jetzt, heute, Monat), Verbrauch je Zeitraum und Bereich, Herkunft, Zählervergleich, letzte Tage, Arbeitspreise heute/morgen, Monate je Anbieter |
| **Solar** | Übersicht, Smart-Laden, Steuerung (inkl. Lastspitzen) und Werte der Solaranlage |
| **Heizung** | oben alle Daten der Wärmepumpe (Übersicht, Energie, Werte), darunter Wärmepumpe kurz, el. Leistung (gemessen/Gateway) und die Fußbodenheizung getrennt je Wohnung |
| **Einstellungen** | Abschnitte: Allgemein · MQTT · Messstellen · Verträge · Solaranlage · Wärmepumpe · Import · Protokoll |

Auf iPad/iPhone lässt sich die Seite über „Teilen → Zum Home-Bildschirm“ als Web-App mit eigenem Symbol ablegen. Die Bereichsseiten `/solar/` und `/wp/` sind zusätzlich direkt aufrufbar.

| Kosten | Heizung |
|---|---|
| ![Kosten](docs/screenshot-kosten.png) | ![Heizung](docs/screenshot-heizung.png) |

| Solar | Einstellungen → Solaranlage | iPhone |
|---|---|---|
| ![Solar](docs/screenshot-solar.png) | ![Einstellungen](docs/screenshot-einstellungen.png) | ![iPhone](docs/screenshot-iphone.png) |

## Installation

### Windows (exe)

1. Unter *Releases* die ZIP `Energie-Dashboard-MK2-v<Version>-windows.zip` laden und entpacken.
2. `Energie-Dashboard-MK2.exe` starten. Daneben entstehen `config.json` und der Ordner `daten`.
3. Im Browser `http://<IP-des-Rechners>:8100/` öffnen (die Adresse steht auch im Konsolenfenster). Fragt Windows nach der Firewall, „Private Netzwerke“ erlauben.

Das Konsolenfenster bitte nicht mit der Maus markieren lassen – das Programm schaltet die Schnellbearbeitung ab, damit ein Klick die Abfrage nicht anhält. Beim Schließen des Fensters beendet es eine eigene Netzladung/Entladung des Speichers sauber.

### Linux / Raspberry Pi / OpenWrt

```bash
# Raspberry Pi / Debian
sudo cp -r Energie-Dashboard-MK2 /opt/
sudo cp /opt/Energie-Dashboard-MK2/tools/linux/energie-dashboard.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now energie-dashboard

# OpenWrt (z. B. GL.iNet Brume 2)
opkg update && opkg install python3
# Projekt nach /root/Energie-Dashboard-MK2 kopieren
cp tools/openwrt/energie-dashboard /etc/init.d/ && chmod +x /etc/init.d/energie-dashboard
/etc/init.d/energie-dashboard enable && /etc/init.d/energie-dashboard start
```

## Erste Schritte

1. **Einstellungen → MQTT**: Broker eintragen und speichern. Der Broker gilt für alle Bereiche.
2. **Einstellungen → Solaranlage**: Adresse des SDongles/Wechselrichters, „Verbindung testen“.
3. **Einstellungen → Wärmepumpe**: Adresse des Connect-Key, Token anfordern (Tasten WLAN + Wireless 1 s drücken, dann innerhalb von 5 min „Token anfordern“).
4. **Einstellungen → Messstellen**: Topics der Shellys und Zähler eintragen. „Topics im Broker suchen“ listet alles, was gerade gesendet wird – in ein Topic-Feld klicken, dann auf das gefundene Topic.
5. **Einstellungen → Verträge**: Namen der beiden Anbieter, Preisart und Aufschlag eintragen.

## Umstieg von den bisherigen Programmen

1. Das **Bosch-WP-Dashboard** und das **Huawei-Solar-Dashboard beenden.** Zwei Programme am selben Wechselrichter stören sich (der SDongle erlaubt nur wenige Verbindungen), und zwei Steuerungen am selben Speicher sind gefährlich.
2. Energie-Dashboard starten, **Einstellungen → Import**: die jeweilige `config.json` auswählen, „Übernehmen“.
   - Wärmepumpe: Gateway-Adresse und **Token** (kein neuer Tastendruck nötig), Abfrage-Einstellungen, MQTT-Basis-Topic und -Auswahl.
   - Solar: Wechselrichter, **PIN**, bestätigte Anlage, Smart-Laden, Lastspitzen, Verbraucher-Sensoren, MQTT-Basis-Topic und -Auswahl.
   - Ist noch kein Broker eingetragen, wird er übernommen.
   - **Zur Sicherheit** ist die Steuerung danach **gesperrt** und Smart-Laden/Lastspitzen stehen auf **Probebetrieb**. Unter *Einstellungen → Solaranlage → Steuerung* (mit PIN) und im Reiter *Solar* (Smart-Laden/Steuerung) bewusst wieder freigeben.
3. Optional die Verläufe übernehmen: vor dem ersten Start die Dateien aus dem alten `daten`-Ordner nach `daten\solar\` bzw. `daten\waermepumpe\` kopieren (gleiche Dateinamen).

Die MQTT-Topics bleiben gleich (`huawei_solar/…`, `bosch_wp/…`) – andere Dashboards, die sie lesen, laufen weiter.

## Messstellen

![Messstellen](docs/screenshot-messstellen.png)

| Messstelle | Vorzeichen | Typische Quelle |
|---|---|---|
| Wärmepumpe innen | + = Verbrauch | Shelly-Skript `…/Power` an der Inneneinheit (mit Heizstab) |
| Wärmepumpe außen | + = Verbrauch | Shelly-Skript `…/Power` an der Außeneinheit |
| Solaranlage inkl. Speicher | **+ = Erzeugung** | Shelly an der Zuleitung des Wechselrichters |
| Zähler Z1 / Z2 | + = Bezug | bitShake/Tasmota-Skript: `/Keller/Schaltschrank/Z1/power`, `…/e_in`, `…/e_out` |
| Wohnung 1 / 2 | + = Verbrauch | später: Shelly an den Unterzählern |
| E-Auto Ladepunkt 1 / 2 | + = Verbrauch | später: Wallbox oder Shelly |
| Klimaanlage 1 / 2 | + = Verbrauch | Shelly an der Zuleitung oder MQTT der Klimaanlage |

- **JSON-Feld**: leer, wenn die Nachricht eine reine Zahl ist; sonst der Pfad, z. B. `total_act_power` (Shelly `emdata:0`) oder `E320.Power` (Tasmota).
- **Faktor**: −1 dreht das Vorzeichen, 1000 rechnet kW in W um. Zählerstände in kWh (Wh → 0,001).
- **Rolle der Zähler**: Z1 = *Netzanschluss* (gesamt, Zweirichtung), Z2 = *Wärmepumpen-Zweig* (Kaskade). Ist es bei dir anders herum, einfach die Rollen tauschen. Möglich ist auch „Haushalts-Zweig“.
- **Zweig der Wohnungen/Ladepunkte/Klimaanlagen**: „Haushalt“ (hinter dem Huawei-Zähler, Vertrag Haushalt) oder „am WP-Zähler, parallel zur Wärmepumpe“ (Vertrag Wärmepumpe, z. B. eine Klimaanlage oder Wallbox, die mit über den WP-Zähler läuft). Sie hängt dann **neben** der Wärmepumpe am WP-Zähler, nicht hinter ihr; ihr Verbrauch zählt zum WP-Zähler, aber nicht zur Wärmepumpe.
- **Max. Alter**: Werte, die älter sind (Standard 60 s), gelten als veraltet. Sendet ein Zähler nur alle 5 Minuten, rechnet das Programm die Netzleistung live aus Huawei-Zähler und Shellys; die Zählerstände werden trotzdem für die Tagesbilanz verwendet.
- **Eigene Messstellen**: bis zu 12 frei hinzufügbare MQTT-Messstellen mit eigenem Namen, jeweils einem Strang im Anlagenschema zugewiesen (Hausverteilung, WP-Zähler, in Wohnung 1/2 oder im Allgemeinstrom).
- **Weitere Verbraucher**: 2 Wohnungen, 2 Ladepunkte, 2 Klimaanlagen, 2 Waschmaschinen, 2 Trockner, 2 E-Fahrräder. Geräte können „in Wohnung 1/2“ hängen (hinter deren Unterzähler) – dann stehen sie im Anlagenschema neben der Wohnung und werden von ihr abgezogen.
- **Rohrtemperaturen**: sieben Anlegefühler per MQTT (WP Vorlauf/Rücklauf, Heizung Vorlauf/Rücklauf, Zirkulation, Kaltwasser, Warmwasser) mit Korrektur in K; Anzeige im Reiter Heizung → Anlage direkt an den Rohren, inkl. Spreizung.
- **Unterzähler hinter dem Haushalt**: wahlweise hängen die Unterzähler im Anlagenschema hinter dem Haushalt (ganzer Zweig), ergänzt um einen virtuellen Zähler „Allgemeinstrom“ = Haushalt − Unterzähler (Name einstellbar).
- **Eigene Diagramme**: unter Einstellungen → Diagramme beliebige MQTT-Werte als Liniendiagramm für die Reiter Solar oder Heizung (unter dem Verlauf, bis 72 h).
- **Preisbestandteile**: Verträge können statt Aufschlag/Grundpreis die einzelnen Bestandteile vom Preisblatt (brutto) mit Stichtagen bekommen.
- **Gruppen**: Feld „Gruppe“ je Messstelle, z. B. „Wohnung EG“; im Reiter Kosten erscheint der monatliche Verbrauch je Gruppe (kWh, Netzkosten, Eigenversorgung) und je Gruppe ein Diagramm „Woher kam der Strom?“ (Zeitraum und Monate).
- **Netzleistung im Energiefluss**: „Huawei-Zähler + WP-Zweig“ (Standard, gleicher Messzeitpunkt wie der Reiter Solar) oder „Zähler am Netzanschluss“. Der Shelly der Solaranlage dient bei verbundenem Wechselrichter als Gegenprobe.
- **Fußbodenheizung – eigene Topics**: je Regler (z. B. einer je Wohnung) ein eigenes MQTT-Topic mit Name und Wohnung; ohne eingetragene Topics automatische Erkennung über das Basis-Topic.
- **Fußbodenheizung**: Je Aktor muss nichts eingetragen werden. Die HmIP-MQTT-Bridge sendet jedes Gerät unter `<Basis-Topic>/<Raum>/<Gerät>/json` (Standard-Basis `homematic`). Das Dashboard abonniert `<Basis-Topic>/#` und nimmt jedes Gerät mit Ventilwerten automatisch auf – also beide Fußbodenheizungsaktoren; Thermostate, Fensterkontakte usw. werden ignoriert. In den Einstellungen bekommt jeder erkannte Aktor eine Zeile: eigener Name, Zuordnung zur Wohnung („gehört zu Wohnung 1/2“), „anzeigen“ und darunter seine Zonen mit eigenem Namen. Im Reiter Heizung hat jede Wohnung ihren eigenen Bereich mit ihrem Regler.
- **Strompreis per MQTT** (optional): ein Vertrag kann seinen Preis aus einem Topic lesen (ct/kWh, €/kWh → Faktor 100).

## Energiefluss – so wird gerechnet

```
Netz ── Z1 ──┬── Z2 ──┬── Wärmepumpe (innen / außen)
             │        └── parallel am WP-Zähler: z. B. Klimaanlage, Wallbox
             │
             └── Huawei-Zähler ── Hausverteilung ── Haushalt, Wohnung 1/2, Ladepunkte
                                       └── Wechselrichter (PV + Speicher)
```

- **Netzleistung**: Zähler am Netzanschluss, wenn aktuell; sonst *WP-Zweig − Huawei-Zähler*.
- **Wärmepumpe**: Shelly innen + außen; Ersatz: Zähler des WP-Zweigs, dann el. Leistung laut Gateway.
- **Haushalt** = Solaranlage + Netz − WP-Zweig (Bilanz). Aktive Wohnungen/Ladepunkte werden davon abgezogen, der Rest heißt „Haushalt (Rest/Allgemein)“.
- **Kaskade**: Netzbezug fließt zuerst in den WP-Zweig (Vertrag Wärmepumpe), den Rest bezieht der Haushalt (Vertrag Haushalt). Gibt der Haushaltszweig PV- oder Speicherstrom ab, versorgt er zuerst die Wärmepumpe, der Rest geht ins Netz.
- **Verteilung**: PV → Haushalt, Wärmepumpe, Speicher, Wandlungsverluste, Einspeisung; Speicher → Haushalt, Wärmepumpe; Netz (Haushalt) → Haushalt und Netzladung des Speichers; Netz (WP) → WP-Zweig. Innerhalb eines Zweigs bekommen alle Verbraucher denselben Mix.
- **Wandlungsverluste** = PV + Entladung − Ladung − Wechselrichter-Abgabe.
- Passen Messungen nicht zusammen (unterschiedliche Zeitpunkte), erscheint eine **Messabweichung** statt falscher Zahlen.
- Die Energie wird alle 2 s aufsummiert (Tagesbilanz in `daten/energie/tage.json`, 800 Tage).

## Stromverträge und Kosten

| Feld | Bedeutung |
|---|---|
| Name | frei, z. B. „Tibber“, „SimplyGreen“ – erscheint überall auf der Seite und per MQTT |
| Preisart | **dynamisch** (Börsenpreis + Aufschlag), **fest** oder **per MQTT** |
| Aufschlag netto | Netzentgelt, Umlagen, Stromsteuer, Anbietergebühr in ct/kWh |
| MwSt | Endpreis = (Börsenpreis + Aufschlag) × (1 + MwSt) |
| Fester Preis | Arbeitspreis bei „fest“ und **Ersatzpreis**, wenn kein Börsen-/MQTT-Preis da ist |
| Grundpreis | €/Monat, anteilig in den Monats-/Jahreskosten |
| lädt den Speicher | der Haushaltsvertrag lädt den Speicher selbst (z. B. Tibber mit Huawei-Anbindung) |

- Der Börsenpreis (EPEX Day-Ahead, 15 min) kommt aus derselben Quelle wie Smart-Laden; die Gebotszone wird im Reiter *Solar → Smart-Laden* eingestellt.
- **Monate je Anbieter** (Reiter Kosten): je Monat und Vertrag der Netzbezug in kWh, Arbeitspreis, Grundpreis (anteilig nach erfassten Tagen), Summe und Ø-Preis – als Diagramm (kWh oder €) und Tabelle.
- Kosten werden im Augenblick des Bezugs mit dem gerade gültigen Preis berechnet. Die Rechnung des Netzbetreibers kann leicht abweichen (Messzeitpunkte, Abrechnungsregeln).
- **Hinweis „lädt den Speicher“**: Steuert der Anbieter den Speicher bereits, sollte Smart-Laden höchstens im Probebetrieb laufen – sonst regeln zwei Systeme denselben Akku. Die Seiten weisen darauf hin.

## MQTT

Ein Broker für alles (Einstellungen → MQTT). Jeder Bereich sendet unter seinem Basis-Topic, jeder Wert als eigenes Topic, und jeder Wert lässt sich einzeln ab- oder anwählen.

| Bereich | Basis-Topic | Auswahl |
|---|---|---|
| Solar | `huawei_solar/…` (wie bisher) | Solar → Werte |
| Wärmepumpe | `bosch_wp/…` (wie bisher) | Heizung → Werte |
| Energie | `energie/…` | Einstellungen → MQTT |

Energie-Topics (Auszug):

```
energie/leistung/pv_w                 energie/leistung/netz_w (+ Bezug)
energie/leistung/haushalt_gesamt_w    energie/leistung/waermepumpe_w (nur WP)
energie/leistung/wp_zaehler_w         (WP + parallele Verbraucher am WP-Zähler)
energie/leistung/netz_haushalt_w      energie/leistung/netz_waermepumpe_w
energie/verbraucher/<bereich>_w       z. B. wohnung1_w, wp_innen_w, haushalt_w
energie/herkunft/waermepumpe/pv_pct   …/akku_pct, …/netz_pct (auch für haushalt, wp_zaehler)
energie/tarif/haus/name               energie/tarif/haus/preis_ct
energie/tarif/wp/name                 energie/tarif/wp/preis_ct
energie/heute/kosten_haushalt_eur     energie/heute/kosten_waermepumpe_eur
energie/heute/verbrauch_<bereich>_kwh energie/heute/einspeisung_kwh
energie/monat/bezug_haushalt_kwh      energie/monat/kosten_haushalt_eur
energie/monat/bezug_waermepumpe_kwh   energie/monat/kosten_waermepumpe_eur
energie/akku/soc_pct                  energie/quote/autarkie_pct
energie/status                        online/offline (Last Will)
```

## Sicherheit

- Alle Sicherheitsfunktionen des Huawei-Solar-Dashboards sind unverändert übernommen: Steuerung ab Werk gesperrt; Freigabe nur mit PIN (≥ 4 Zeichen) und bestätigter Anlage; Seriennummer wird direkt vor jedem Schreiben aus dem Gerät gelesen; nur freigegebene Register; Rücklese-Prüfung; Entladeschluss nie unter 5 %; Smart-Laden und Lastspitzen ab Werk im Probebetrieb; Budget-, Zeit- und Störungsgrenzen; nach einem Absturz wird eine eigene Ladung beim nächsten Start beendet; PIN-Sperre nach 5 Fehlversuchen.
- Die Wärmepumpe wird nur gelesen.
- Der Import der alten Einstellungen versetzt die Solar-Steuerung immer in den sicheren Zustand und verlangt die aktuelle PIN, wenn schon eine gesetzt ist.
- Broker und Port lassen sich nur zentral unter Einstellungen ändern.
- Die Webseite hat keine Anmeldung und gehört nur ins Heimnetz (keine Portweiterleitung ins Internet). Änderungen über fremde Webseiten (CSRF) werden abgewiesen.

## Konfiguration

Alle Einstellungen stehen in **einer** `config.json` neben der exe (Beispiel: `config.beispiel.json`):

| Abschnitt | Inhalt |
|---|---|
| `web` | `port` (Standard 8100), `titel` |
| `mqtt` | gemeinsamer Broker: `aktiv`, `host`, `port`, `benutzer`, `passwort`, `client_id` (Bereiche: `-solar`, `-wp`) |
| `system` | `standby_verhindern` (Windows) |
| `energie` | `mqtt` (Energie-Topics), `max_alter_s`, `messstellen`, `heizung`, `tarife` |
| `solar` | `titel`, `wechselrichter`, `mqtt` (Topic-Einstellungen), `steuerung`, `smart`, `lastspitze`, `verbraucher` |
| `waermepumpe` | `titel`, `gateway` (inkl. Token), `mqtt` (Topic-Einstellungen) |

Daten liegen in `daten/` (`energie/`, `solar/`, `waermepumpe/`, `protokoll.log`).

## Simulatoren und Tests

Ohne echte Anlage ausprobieren:

```bash
python tools/mini_broker.py 1883
python tools/huawei_simulator.py --port 1502
python tools/k40_simulator.py --http --knopf-immer --auth-port 9442 --daten-port 9443
python app.py
python tools/messstellen_simulator.py --broker 127.0.0.1 --port 1883 --dashboard http://127.0.0.1:8100 --wohnungen
```

Der Messstellen-Simulator sendet Shelly-Werte (Heizstab heizt jede Stunde von Minute 20 bis 30), Zähler Z1/Z2 und zwei Fußbodenheizungsaktoren.

Tests (der GitHub-Workflow baut nur, wenn alle bestehen):

```bash
python -m unittest tests.test_energie_fluss tests.test_wp_werte tests.test_wp_konfig tests.test_solar_sicherheit tests.test_solar_lastspitze
python -m unittest tests.test_wp_ende_zu_ende      # Wärmepumpe, ca. 10 s
python -m unittest tests.test_solar_integration    # Solar-Steuerung und Sperrfälle, ca. 5 min
python -m unittest tests.test_energie_gesamt       # alles zusammen, ca. 20 s
```

## exe bauen

- **GitHub Actions**: jeder Push baut nach bestandenen Tests die exe; eine neue Versionsnummer (`APP_VERSION` in `app.py`) erzeugt ein Release mit der ZIP (exe, README, Beispielkonfiguration, `daten/`, `tools/`, `docs/`).
- **Offline**: siehe [`offline_build_kit/ANLEITUNG.md`](offline_build_kit/ANLEITUNG.md) – Mac lädt die Pakete, Windows 10 baut ohne Internet dieselbe ZIP.
