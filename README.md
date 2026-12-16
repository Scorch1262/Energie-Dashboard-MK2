# Energie-Dashboard-MK2

**Ein Programm für die ganze Haus-Energie** – Solaranlage, Wärmepumpe, Zähler, Verbraucher, Stromverträge und eigene MQTT-Diagramme auf einer Webseite im Heimnetz. Es ersetzt das *Bosch-WP-Dashboard-MK1* und das *Huawei-Solar-Dashboard-MK1*.

![Übersicht](docs/screenshot-uebersicht.png)

| | |
|---|---|
| **Solaranlage** | Huawei SUN2000 mit LUNA2000-Speicher direkt per Modbus TCP – Steuerung mit PIN, Smart-Laden nach Börsenpreis und PV-Prognose, Lastspitzen abfangen |
| **Wärmepumpe** | Bosch über die *K 40 RF Local API* des Connect-Key (nur lesend) – alle Werte, Anlagenbild mit Rohrtemperaturen, Arbeitszahlen/JAZ |
| **Messstellen** | Shellys, Zähler Z1/Z2 (Messkonzept 8), Wohnungen, Ladepunkte, Geräte, eigene Messstellen, Rohrfühler, Fußbodenheizung (Homematic IP) – alles per MQTT |
| **Energiefluss** | Anlagenschema mit Zählerkaskade und beiden Stromanbietern, Sankey „woher → wohin“, Herkunft des Stroms je Bereich |
| **Kosten** | zwei Stromverträge (dynamisch, fest oder per MQTT, auch mit Preisbestandteilen), Kosten je Vertrag, Bereich, Monat und Gruppe |
| **Diagramme** | eigener Reiter mit MQTT-Diagrammen – Konfiguration aus dem **MQTT-Dashboard-MK4** hochladbar |

Nur Python-Standardbibliothek – läuft als Windows-exe, unter Linux, auf dem Raspberry Pi und auf OpenWrt-Routern (z. B. GL.iNet Brume 2). Aktuelle Version: **2.1.0** (Änderungen: [CHANGELOG.md](CHANGELOG.md)).

## Inhalt

1. [Installation](#1-installation)
2. [Erste Schritte](#2-erste-schritte)
3. [Die Reiter](#3-die-reiter)
4. [Messstellen](#4-messstellen)
5. [Reiter Diagramme und MQTT-Dashboard-MK4](#5-reiter-diagramme-und-mqtt-dashboard-mk4)
6. [Energiefluss – so wird gerechnet](#6-energiefluss--so-wird-gerechnet)
7. [Stromverträge und Kosten](#7-stromverträge-und-kosten)
8. [MQTT](#8-mqtt)
9. [Umstieg von den bisherigen Programmen](#9-umstieg-von-den-bisherigen-programmen)
10. [Sicherheit](#10-sicherheit)
11. [Konfiguration und Daten](#11-konfiguration-und-daten)
12. [Simulatoren, Tests, exe bauen](#12-simulatoren-tests-exe-bauen)

---

## 1. Installation

### Windows (exe)

1. Unter *Releases* `Energie-Dashboard-MK2-v<Version>-windows.zip` laden und entpacken.
2. `Energie-Dashboard-MK2.exe` starten – daneben entstehen `config.json` und der Ordner `daten`.
3. Im Browser `http://<IP-des-Rechners>:8100/` öffnen (Adresse steht im Konsolenfenster). Fragt Windows nach der Firewall: „Private Netzwerke“ erlauben.

Das Konsolenfenster nicht mit der Maus markieren (die Schnellbearbeitung ist abgeschaltet, damit ein Klick die Abfrage nicht anhält). Beim Schließen beendet das Programm eine eigene Netzladung/Entladung des Speichers sauber.

### Linux / Raspberry Pi / OpenWrt

```bash
# Raspberry Pi / Debian
sudo cp -r Energie-Dashboard-MK2 /opt/
sudo cp /opt/Energie-Dashboard-MK2/tools/linux/energie-dashboard.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now energie-dashboard

# OpenWrt (z. B. GL.iNet Brume 2) – Projekt nach /root/Energie-Dashboard-MK2 kopieren
opkg update && opkg install python3
cp tools/openwrt/energie-dashboard /etc/init.d/ && chmod +x /etc/init.d/energie-dashboard
/etc/init.d/energie-dashboard enable && /etc/init.d/energie-dashboard start
```

Auf iPad/iPhone lässt sich die Seite über „Teilen → Zum Home-Bildschirm“ als Web-App ablegen.

## 2. Erste Schritte

| Schritt | Wo | Was |
|---|---|---|
| 1 | Einstellungen → **MQTT** | Broker eintragen – gilt für alle Bereiche |
| 2 | Einstellungen → **Solaranlage** | Adresse des SDongles/Wechselrichters, „Verbindung testen“ |
| 3 | Einstellungen → **Wärmepumpe** | Adresse des Connect-Key; Tasten WLAN + Wireless 1 s drücken, innerhalb von 5 min „Token anfordern“ |
| 4 | Einstellungen → **Messstellen** | Topics der Shellys und Zähler – „Topics im Broker suchen“ listet alles, was gesendet wird |
| 5 | Einstellungen → **Verträge** | Namen der beiden Anbieter, Preisart, Aufschlag oder Preisbestandteile |
| 6 | Reiter **Diagramme** | optional: Konfiguration des MQTT-Dashboard-MK4 hochladen |

Wer von den alten Programmen kommt: zuerst [Abschnitt 9](#9-umstieg-von-den-bisherigen-programmen).

## 3. Die Reiter

Alles läuft über **einen** Port (Standard **8100**):

| Reiter | Inhalt |
|---|---|
| **Übersicht** | Kennzahlen · Anlagenschema (Netz, beide Stromanbieter mit aktuellem Bezug und Preis, Z1/Z2, Wärmepumpe, Haushalt mit Unterzählern) · Energiefluss „woher → wohin“ (jetzt/heute) mit Anteil der Solaranlage · Bereiche mit Herkunft des Stroms · Verlauf mit Strompreisen · Automatik-Status |
| **Kosten** | Verträge (Preis jetzt, heute, Monat) · Verbrauch je Zeitraum und Bereich · Zählervergleich · letzte Tage · Arbeitspreise heute/morgen · Monate je Anbieter · Monatsverbrauch je Gruppe mit „Woher kam der Strom?“ je Gruppe |
| **Solar** | Übersicht, Smart-Laden, Steuerung (inkl. Lastspitzen) und Werte der Solaranlage · eigene Diagramme · darunter der Abgleich „Reiter Solar ↔ Übersicht“ |
| **Heizung** | alle Daten der Wärmepumpe (Übersicht, Anlage mit Rohrtemperaturen, Energie, Werte) · eigene Diagramme · Wärmepumpe kurz und el. Leistung · Fußbodenheizung je Wohnung |
| **Diagramme** | eigene MQTT-Diagramme nach Gruppen, 1–4 Spalten ([Abschnitt 5](#5-reiter-diagramme-und-mqtt-dashboard-mk4)) |
| **Einstellungen** | Allgemein · MQTT · Messstellen · Verträge · Diagramme · Solaranlage · Wärmepumpe · Import · Protokoll |

**Alle Verlaufsdiagramme** bieten die Zeiträume **1 h · 6 h · 12 h · 24 h · 48 h · 72 h**; aufbewahrt werden jeweils 72 Stunden. Die Bereichsseiten `/solar/` und `/wp/` sind zusätzlich direkt aufrufbar.

| Kosten | Heizung |
|---|---|
| ![Kosten](docs/screenshot-kosten.png) | ![Heizung](docs/screenshot-heizung.png) |

| Solar | Einstellungen → Solaranlage | iPhone |
|---|---|---|
| ![Solar](docs/screenshot-solar.png) | ![Einstellungen](docs/screenshot-einstellungen.png) | ![iPhone](docs/screenshot-iphone.png) |

## 4. Messstellen

Einstellungen → Messstellen ist in nummerierte Bereiche gegliedert: **Grundeinstellungen**, **1 Zähler & Hauptmessstellen**, **2 Wohnungen**, **3 Verbraucher & Geräte**, **4 Eigene Messstellen**, **5 Rohrtemperaturen**, **6 Fußbodenheizung**, darunter die Topic-Suche.

![Messstellen](docs/screenshot-messstellen.png)

### Zähler & Hauptmessstellen

| Messstelle | Vorzeichen | Typische Quelle |
|---|---|---|
| Wärmepumpe innen / außen | + = Verbrauch | Shelly an der Zuleitung (innen mit Heizstab) |
| Solaranlage inkl. Speicher | **+ = Erzeugung** | Shelly an der Zuleitung des Wechselrichters |
| Zähler Z1 / Z2 | + = Bezug | bitShake/Tasmota: `/Keller/Schaltschrank/Z1/power`, `…/e_in`, `…/e_out` |

- **Rolle der Zähler**: Z1 = *Netzanschluss* (gesamt), Z2 = *Wärmepumpen-Zweig* (Kaskade). Ist es anders herum, Rollen tauschen; möglich ist auch „Haushalts-Zweig“.
- **Netzleistung im Energiefluss**: „Huawei-Zähler + WP-Zweig“ (Standard, gleicher Messzeitpunkt wie der Reiter Solar) oder „Zähler am Netzanschluss“.

### Wohnungen, Verbraucher, eigene Messstellen

- **Wohnungen 1/2** (Unterzähler), **Ladepunkte 1/2**, **Klimaanlagen 1/2**, **Waschmaschinen 1/2**, **Trockner 1/2**, **E-Fahrräder 1/2** und bis zu **12 eigene Messstellen** mit frei wählbarem Namen.
- **Strang im Anlagenschema** je Messstelle: an der Hausverteilung · am WP-Zähler parallel zur Wärmepumpe (Vertrag Wärmepumpe) · in Wohnung 1/2 (wird vom Wohnungszähler abgezogen) · im Allgemeinstrom.
- **Unterzähler hinter dem Haushalt** (wahlweise): Haushalt zeigt den ganzen Zweig, dahinter die Unterzähler und ein virtueller Zähler „Allgemeinstrom“ = Haushalt − Unterzähler (Name einstellbar). Hinter jedem Unterzähler mit Messstellen steht ein virtueller „Rest“.
- **Gruppe** je Messstelle (z. B. „Wohnung EG“) – im Reiter Kosten erscheint der Monatsverbrauch je Gruppe.

### Rohrtemperaturen und Fußbodenheizung

- **Rohrtemperaturen**: sieben Anlegefühler (WP Vorlauf/Rücklauf, Heizung Vorlauf/Rücklauf, Zirkulation, Kaltwasser, Warmwasser) mit Korrektur in K – Anzeige im Reiter Heizung → Anlage direkt an den Rohren.
- **Fußbodenheizung (Homematic IP)** über die HmIP-MQTT-Bridge: entweder **eigene Topics je Regler** (Name, Topic, Wohnung) oder automatische Erkennung über das Basis-Topic (`<Basis>/<Raum>/<Gerät>/json`, Standard `homematic`). Je Aktor und Zone ein eigener Name, im Reiter Heizung je Wohnung ein eigener Bereich.

### Allgemein

- **JSON-Feld**: leer bei reiner Zahl, sonst der Pfad, z. B. `total_act_power` oder `E320.Power`.
- **Faktor**: −1 dreht das Vorzeichen, 1000 rechnet kW in W um; Zählerstände in kWh (Wh → 0,001).
- **Max. Alter** (Standard 60 s): ältere Werte gelten als veraltet. Zähler, die nur alle 5 min senden, werden live durch Huawei-/Shelly-Werte ersetzt; ihre Zählerstände zählen trotzdem für die Tagesbilanz.
- Shellys senden nur alle 5 s – Leitungen im Anlagenschema schalten deshalb mit Hysterese (an ab 3 W, aus erst nach 15 s unter 2 W) und flackern nicht.

## 5. Reiter Diagramme und MQTT-Dashboard-MK4

![Diagramme](docs/screenshot-diagramme.png)

### Konfiguration übernehmen

1. Im **MQTT-Dashboard-MK4**: Einstellungen → *Konfiguration sichern* → **Konfiguration herunterladen**.
2. Hier im Reiter **Diagramme** auf **⇪ Konfiguration hochladen** (oder Einstellungen → Diagramme → *Reiter Diagramme*) und die Datei wählen.
3. **Ersetzen** tauscht alle Diagramme, Gruppen und virtuellen Topics aus, **Anhängen** fügt sie hinzu.

Übernommen werden **Diagramme, Gruppen, virtuelle Topics** und der Standard-Zeitraum – auch aus Dateien der v1.x (`mqtt_dashboard_config.json`). Schalter, Slider und Anzeigen gehören nicht zu diesem Programm und werden übersprungen. **⇩ Export** (Einstellungen → Diagramme) schreibt die Diagramme im MK4-Format, die Datei lässt sich dort wieder hochladen. Die Topics abonniert das Programm über den gemeinsamen Broker.

### Diagramme

| Einstellung | Bedeutung |
|---|---|
| Name, Gruppe | Überschrift und Gruppe (Gruppen mit Name und Farbe unter Einstellungen → Diagramme) |
| Topics | bis zu 12, je mit Bezeichnung, **eigener Einheit**, **Achse** (auto/links/rechts), Farbe, optional JSON-Feld und Faktor |
| Standard-Einheit | für Topics ohne eigene Einheit |
| Y-Min/Max links und rechts | feste Achsengrenzen, leer = automatisch |
| Höhe | **Klein 160 px · Mittel 240 px · Groß 360 px** – wie im MK4 |
| Linienart | Linie oder **Stufen** (Schaltzustände 0/1) |
| Zeitraum | wie Ansicht oder fest 1/6/12/24/48/72 h |
| Fläche füllen | halbtransparente Fläche unter den Linien |

- **Achse „auto“**: Topics mit der Einheit des ersten Topics links, andere Einheiten auf einer zweiten Achse rechts (Einheit über der Achse in Linienfarbe).
- **Ansicht**: Zeitraum, **1–4 Spalten** und Gruppenfilter oben rechts (je Browser gemerkt). Legende mit aktuellem Wert – anklicken blendet eine Linie aus; Maus auf dem Diagramm zeigt Zeitpunkt und Werte. ▲▼ verschiebt ein Diagramm innerhalb seiner Gruppe, ✎ bearbeitet oder löscht es, **+ Diagramm** legt ein neues an.
- **Virtuelle Topics**: Wert aus bis zu 8 Quell-Topics per Formel – `a`, `b`, … für die Quellen, Rechenzeichen, Vergleiche und `abs min max round pow sqrt log log10 exp floor ceil sin cos tan pi`, z. B. `max(0, b - a)`. Der Name des virtuellen Topics wird im Diagramm wie ein Topic eingetragen.
- **Aufzeichnung**: je Topic ein Minutenmittel über 72 h (`daten/energie/reiter_diagramme.json`), bei Stufen der letzte Wert der Minute. Zahlen mit Dezimalkomma („21,5“) werden erkannt.

### Eigene Diagramme in Solar und Heizung

Unabhängig vom Reiter Diagramme lassen sich unter Einstellungen → Diagramme bis zu 12 Diagramme mit je 6 Linien direkt unter dem Verlauf der Reiter Solar oder Heizung anzeigen (je Einheit eine eigene Achse).

## 6. Energiefluss – so wird gerechnet

```
Netz ── Z1 ──┬── Z2 ──┬── Wärmepumpe (innen / außen)
             │        └── parallel am WP-Zähler: z. B. Klimaanlage, Wallbox
             │
             └── Huawei-Zähler ── Hausverteilung ── Haushalt, Wohnungen, Ladepunkte, Geräte
                                       └── Wechselrichter (PV + Speicher)
```

- **Netzleistung**: Standard *WP-Zweig − Huawei-Zähler* (gleicher Modbus-Abruf wie der Reiter Solar); sonst bzw. auf Wunsch der Zähler am Netzanschluss.
- **Wärmepumpe**: Shelly innen + außen; Ersatz: Zähler des WP-Zweigs, dann el. Leistung laut Gateway.
- **Haushalt** = Solaranlage + Netz − WP-Zweig. Aktive Unterzähler werden davon abgezogen, der Rest ist „Haushalt (Rest/Allgemein)“ bzw. der Allgemeinstrom.
- **Kaskade**: Netzbezug fließt zuerst in den WP-Zweig (Vertrag Wärmepumpe), den Rest bezieht der Haushalt (Vertrag Haushalt). PV- oder Speicherstrom aus dem Haushaltszweig versorgt zuerst die Wärmepumpe, der Rest geht ins Netz.
- **Verteilung**: PV → Haushalt, Wärmepumpe, Speicher, Wandlungsverluste, Einspeisung; Speicher → Haushalt, Wärmepumpe; Netz → je Vertrag. Innerhalb eines Zweigs bekommen alle Verbraucher denselben Mix.
- **Wandlungsverluste** = PV + Entladung − Ladung − Wechselrichter-Abgabe. Passen Messungen nicht zusammen, erscheint eine **Messabweichung** statt falscher Zahlen.
- Aufsummiert wird alle 2 s (Tagesbilanz in `daten/energie/tage.json`, 800 Tage).
- Der Reiter Solar zeigt die Sicht des Wechselrichters (sein „Netz“ ist der Huawei-Zähler) – der **Abgleich** unter der Solaranlage erklärt die Unterschiede zur Übersicht.

## 7. Stromverträge und Kosten

| Feld | Bedeutung |
|---|---|
| Name | frei, z. B. „Tibber“, „SimplyGreen“ – erscheint überall auf der Seite und per MQTT |
| Preisart | **dynamisch** (Börsenpreis + Aufschlag), **fest** oder **per MQTT** (ct/kWh; €/kWh → Faktor 100) |
| Aufschlag netto, MwSt | Endpreis = (Börsenpreis + Aufschlag) × (1 + MwSt) |
| Preisbestandteile | statt Aufschlag/Grundpreis die Werte vom Preisblatt, je Zeitraum mit Stichtag („gültig ab“): **brutto oder netto**, **einzeln** (Steuern/Umlagen, Netzentgelte, Messentgelte in €/Monat oder €/Jahr, Versorgeranteil) oder **nur Summen** (Verbrauchspreis und Grundpreis gesamt) |
| Fester Preis | Arbeitspreis bei „fest“ und Ersatz, wenn kein Börsen-/MQTT-Preis da ist |
| Grundpreis | €/Monat, anteilig in Monats-/Jahreskosten |
| lädt den Speicher | der Haushaltsvertrag steuert den Speicher selbst (z. B. Tibber) – Smart-Laden dann höchstens im Probebetrieb |

- **Beispiel Preisblatt**: Zeitraum 1 (gültig ab leer) „nur Summen“, brutto: 9,13 ct/kWh und 7,08 €/Monat. Zeitraum 2 gültig ab 01.01.2027, „einzelne Bestandteile“, netto: Stromsteuer 2,05 · Konzessionsabgabe 0,11 · besondere Netznutzung 2,027 · Netzentgelt 3,36 · Versorgeranteil 2,008 ct/kWh, Messentgelte 2,366 €/Monat, Versorgeranteil-Grundpreis 4,193 €/Monat. Die Kontrollzeile zeigt dann 11,37 ct/kWh und 7,81 €/Monat brutto – wie auf dem Preisblatt.
- Börsenpreis: EPEX Day-Ahead (15 min) aus derselben Quelle wie Smart-Laden; Gebotszone im Reiter Solar → Smart-Laden.
- Kosten werden im Augenblick des Bezugs mit dem gültigen Preis berechnet – die Rechnung des Anbieters kann leicht abweichen.
- **Monate je Anbieter**: Netzbezug, Arbeitspreis, Grundpreis (anteilig nach erfassten Tagen), Summe und Ø-Preis als Diagramm und Tabelle. **Gruppen**: Monatsverbrauch, Netzkosten und Eigenversorgung je Gruppe.

## 8. MQTT

Ein Broker für alles (Einstellungen → MQTT). Jeder Bereich sendet unter seinem Basis-Topic, jeder Wert einzeln ab- oder anwählbar:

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
energie/herkunft/waermepumpe/pv_pct   …/akku_pct, …/netz_pct (auch haushalt, wp_zaehler)
energie/tarif/haus/name               energie/tarif/haus/preis_ct   (ebenso tarif/wp)
energie/heute/kosten_haushalt_eur     energie/heute/kosten_waermepumpe_eur
energie/heute/verbrauch_<bereich>_kwh energie/heute/einspeisung_kwh
energie/monat/bezug_haushalt_kwh      energie/monat/kosten_haushalt_eur   (ebenso waermepumpe)
energie/akku/soc_pct                  energie/quote/autarkie_pct
energie/status                        online/offline (Last Will)
```

Abonniert werden die Topics der Messstellen, der Fußbodenheizung, der eigenen Diagramme, des Reiters Diagramme und ggf. der Strompreise.

## 9. Umstieg von den bisherigen Programmen

1. **Bosch-WP-Dashboard und Huawei-Solar-Dashboard beenden.** Zwei Programme am selben Wechselrichter stören sich, zwei Steuerungen am selben Speicher sind gefährlich.
2. Einstellungen → **Import**: die jeweilige `config.json` wählen, „Übernehmen“.
   - Wärmepumpe: Gateway-Adresse und **Token** (kein neuer Tastendruck), Abfrage, MQTT-Basis-Topic und -Auswahl.
   - Solar: Wechselrichter, **PIN**, bestätigte Anlage, Smart-Laden, Lastspitzen, Verbraucher-Sensoren, MQTT-Auswahl.
   - Ist noch kein Broker eingetragen, wird er übernommen.
   - **Zur Sicherheit** ist die Steuerung danach **gesperrt**, Smart-Laden/Lastspitzen stehen auf **Probebetrieb** – bewusst wieder freigeben.
3. Optional Verläufe übernehmen: vor dem ersten Start die Dateien aus dem alten `daten`-Ordner nach `daten\solar\` bzw. `daten\waermepumpe\` kopieren.

Die MQTT-Topics bleiben gleich – andere Dashboards, die sie lesen, laufen weiter.

## 10. Sicherheit

- Solar-Steuerung ab Werk gesperrt; Freigabe nur mit PIN (≥ 4 Zeichen) und bestätigter Anlage; Seriennummer wird vor jedem Schreiben aus dem Gerät gelesen; nur freigegebene Register mit Rücklese-Prüfung; Entladeschluss nie unter 5 %; Smart-Laden und Lastspitzen ab Werk im Probebetrieb; Budget-, Zeit- und Störungsgrenzen; nach einem Absturz wird eine eigene Ladung beim nächsten Start beendet; PIN-Sperre nach 5 Fehlversuchen.
- Die Wärmepumpe wird nur gelesen.
- Formeln virtueller Topics werden vor dem Rechnen auf erlaubte Ausdrücke geprüft (nur Zahlen, Variablen, Rechenzeichen, Liste erlaubter Funktionen).
- Die Webseite hat keine Anmeldung und gehört nur ins Heimnetz (keine Portweiterleitung). Änderungen über fremde Webseiten (CSRF) werden abgewiesen.

## 11. Konfiguration und Daten

Alle Einstellungen stehen in **einer** `config.json` neben der exe (Beispiel: `config.beispiel.json`):

| Abschnitt | Inhalt |
|---|---|
| `web` | `port` (Standard 8100), `titel` |
| `mqtt` | gemeinsamer Broker: `aktiv`, `host`, `port`, `benutzer`, `passwort`, `client_id` |
| `system` | `standby_verhindern` (Windows) |
| `energie` | `mqtt`, `max_alter_s`, `netz_quelle`, `schema`, `messstellen`, `heizung`, `tarife`, `diagramme` (Solar/Heizung), `reiter` (Reiter Diagramme) |
| `solar` | `wechselrichter`, `mqtt`, `steuerung`, `smart`, `lastspitze`, `verbraucher` |
| `waermepumpe` | `gateway` (inkl. Token), `mqtt` |

| Daten (`daten/`) | Inhalt |
|---|---|
| `energie/` | `tage.json` (Tagesbilanzen), `verlauf.json` (72 h), `diagramme.json`, `reiter_diagramme.json` |
| `solar/`, `waermepumpe/` | Verläufe (72 h), Statistiken, Zustand der Steuerung |
| `protokoll.log` | Protokoll (auch unter Einstellungen → Protokoll) |

## 12. Simulatoren, Tests, exe bauen

Ohne echte Anlage ausprobieren:

```bash
python tools/mini_broker.py 1883
python tools/huawei_simulator.py --port 1502
python tools/k40_simulator.py --http --knopf-immer --auth-port 9442 --daten-port 9443
python app.py
python tools/messstellen_simulator.py --broker 127.0.0.1 --port 1883 --dashboard http://127.0.0.1:8100 --wohnungen --geraete --rohre
```

Der Messstellen-Simulator sendet Shellys, Zähler Z1/Z2, Fußbodenheizung, optional Wohnungen, Geräte und Rohrtemperaturen.

Tests (der GitHub-Workflow baut nur, wenn alle bestehen):

```bash
python -m unittest tests.test_energie_fluss tests.test_reiter tests.test_wp_werte tests.test_wp_konfig tests.test_solar_sicherheit tests.test_solar_lastspitze
python -m unittest tests.test_wp_ende_zu_ende      # Wärmepumpe, ca. 10 s
python -m unittest tests.test_solar_integration    # Solar-Steuerung und Sperrfälle, ca. 5 min
python -m unittest tests.test_energie_gesamt       # alles zusammen, ca. 20 s
```

exe bauen:

- **GitHub Actions**: jeder Push baut nach bestandenen Tests die exe; eine neue Versionsnummer (`APP_VERSION` in `app.py`) erzeugt ein Release mit der ZIP (exe, README, Beispielkonfiguration, `daten/`, `tools/`, `docs/`).
- **Offline** (Offline-Build-Kit v1.0.1): siehe [`offline_build_kit/ANLEITUNG.md`](offline_build_kit/ANLEITUNG.md) – Mac lädt die Pakete, Windows 10 baut ohne Internet dieselbe ZIP.

Technische Notizen für die Weiterentwicklung: [UEBERGABE.md](UEBERGABE.md).
