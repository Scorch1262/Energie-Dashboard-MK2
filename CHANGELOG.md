# Changelog

## 1.1.0 – 2026-12-09

- **Behoben:** Beim Umschalten zwischen Energie, Solar und Wärmepumpe erschien manchmal statt der Seite der Text „HTTP/1.1 200 OK …“. Ursache: Beim Weiterreichen an einen Bereich wurde der Kopfzeilen-Puffer der Verbindung mitgeteilt, sodass auf einer offen gehaltenen Verbindung die Kopfzeilen der vorigen Antwort noch einmal gesendet wurden. Neuer Test stellt den Ablauf nach (mehrere Seiten über eine Verbindung).
- **Anlagenschema:** Z1 und Z2 sind jetzt eigene Knoten mit ihrem Messwert (Bezug/Einspeisung); fehlt der Zähler-Wert, wird der berechnete Wert mit „≈“ gezeigt.
- **Größere Umschalter** Energie · Solar · Wärmepumpe (auf dem Handy über die ganze Breite).
- **Monate je Anbieter** (Kosten): Netzbezug, Arbeitspreis, Grundpreis (anteilig), Summe und Ø-Preis je Vertrag und Monat, Diagramm kWh/€, Einspeisung; neue Schnittstelle `/api/monate`.
- MQTT: `energie/monat/bezug_haushalt_kwh`, `…/bezug_waermepumpe_kwh`, `…/kosten_haushalt_eur`, `…/kosten_waermepumpe_eur`.

## 1.0.0 – 2026-12-09

Erstversion. Ersetzt Bosch-WP-Dashboard-MK1 (v1.1.0) und Huawei-Solar-Dashboard-MK1 (v1.5.3).

- **Ein Programm, ein Port (8100), eine config.json, ein MQTT-Broker** für Solar, Wärmepumpe und Energie
- **Solar** (Seite `/solar/`): alle Funktionen und Sicherheitsfunktionen des Huawei-Solar-Dashboards unverändert – Modbus-Abfrage, Steuerung mit PIN und Anlagen-Bestätigung, Smart-Laden, Schnellaktion, Lastspitzen abfangen, Verlauf, MQTT-Auswahl je Wert
- **Wärmepumpe** (Seite `/wp/`): alle Funktionen des Bosch-WP-Dashboards unverändert – K 40 RF Local API, Erkennung, Werte, Arbeitszahlen, Token-Verwaltung, MQTT-Auswahl je Wert
- **Energie** (Seite `/`):
  - Messstellen per MQTT: Shelly Wärmepumpe innen/außen, Shelly Solaranlage, Zähler Z1/Z2 mit Rollen (Netzanschluss, WP-Zweig, Haushaltszweig), vorbereitet für zwei Wohnungen und zwei E-Auto-Ladepunkte, Fußbodenheizung (HmIP-MQTT-Bridge) mit eigenen Zonennamen, Topic-Suche im Broker
  - Energiefluss nach Messkonzept 8 (Kaskade): Sankey „woher → wohin“ (jetzt und heute), Anlagenschema, Herkunft je Bereich, Verlauf 48 h
  - Zwei Stromverträge mit eigenen Namen: dynamisch (Börsenpreis + Aufschlag), fest oder per MQTT; Grundpreis, Einspeisevergütung, „lädt Speicher“
  - Tagesbilanzen: Energie je Quelle und Bereich, Netzkosten je Vertrag und je Bereich, vermiedene Kosten, Einspeiseerlös, Zählerstände Z1/Z2 im Vergleich
  - Heizung: Wärmepumpe (Gateway) mit gemessener Leistung (Shelly) und Ventilöffnungen der Fußbodenheizung
  - Energie-Werte per MQTT (`energie/…`) mit Auswahl je Wert
- **Import** der config.json der bisherigen Programme (Token, PIN, Anlage, Smart-Laden, Lastspitzen …) – Steuerung danach gesperrt, Automatik im Probebetrieb
- Hinweis auf zwei Steuerungen, wenn der Stromanbieter den Speicher lädt und Smart-Laden scharf ist
- Bereichs-Leiste „Energie · Solar · Wärmepumpe“ auf allen Seiten, neues App-Symbol
- Messstellen-Simulator, Gesamttest, Energiefluss-Tests (20 000 Zufallsfälle); alle Tests der beiden Vorgänger laufen weiter
- GitHub-Actions-Build (Tests auf Windows und Linux, exe, ZIP, Release) und Offline-Build-Kit v1.0.0
