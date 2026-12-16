# Changelog

## 2.1.0 – 2026-12-16

- **Verträge – Preisblätter direkt übernehmen:** Je Zeitraum der Preisbestandteile ist jetzt wählbar:
  - **Werte brutto oder netto** – Netto-Werte (z. B. „So setzen sich Ihre Preise (netto) zusammen“) werden mit der MwSt des Vertrags hochgerechnet.
  - **Einzelne Bestandteile oder nur Summen** – „nur Summen“ für Preisübersichten, die nur Verbrauchspreis und Grundpreis nennen (z. B. „bis 31.12.2026: 9,13 ct/kWh, 7,08 €/Monat brutto“).
  - Netzentgelt-Grundpreis und Messentgelte wahlweise in **€/Monat oder €/Jahr**.
- Bestandteile gegliedert wie auf den Preisblättern: Steuern, Abgaben und Umlagen (inkl. „Aufschlag für besondere Netznutzung“) · Netzentgelte, Messstellenbetrieb · Versorgeranteil (Verbrauchs- und Grundpreis).
- Unter jedem Zeitraum stehen Verbrauchspreis und Grundpreis netto und brutto zum Vergleich mit dem Preisblatt; das MwSt-Feld ist bei Preisbestandteilen immer sichtbar.
- Bestehende Zeiträume (brutto, €/Jahr) bleiben unverändert gültig.

## 2.0.0 – 2026-12-15

- **Neuer Reiter „Diagramme“:** bis zu 60 Liniendiagramme aus MQTT-Topics, nach Gruppen geordnet, 1–4 Spalten, Filter nach Gruppe, Zeitraum 1–72 h. Diagrammhöhen wie im MQTT-Dashboard-MK4 (Klein 160 px, Mittel 240 px, Groß 360 px), Optik wie der Rest des Programms. Je Diagramm bis zu 12 Topics mit eigener Bezeichnung, Farbe, Einheit und Achse (auto/links/rechts, zweite Y-Achse rechts), feste Y-Grenzen je Achse, Linie oder Stufen (Schaltzustände), Fläche füllen, eigener fester Zeitraum. Legende mit aktuellem Wert (anklicken blendet die Linie aus), Tooltip mit Zeitpunkt und Werten. Diagramme direkt im Reiter anlegen, bearbeiten, verschieben und löschen.
- **Konfiguration aus dem MQTT-Dashboard-MK4 hochladen:** die `config.json` des MK4 (Einstellungen → Konfiguration sichern) im Reiter Diagramme oder unter Einstellungen → Diagramme hochladen – Diagramme, Gruppen und virtuelle Topics werden übernommen (auch Dateien aus v1.x), wahlweise **ersetzen** oder **anhängen**. Export im MK4-Format, der sich dort wieder hochladen lässt.
- **Virtuelle Topics** wie im MK4: Wert aus bis zu 8 Quell-Topics per Formel (`a`, `b`, … mit + − × ÷, Vergleichen und Funktionen wie `max`, `min`, `abs`, `round`); die Formel wird vor dem Rechnen auf erlaubte Ausdrücke geprüft.
- Aufzeichnung je Topic als Minutenmittel über 72 h (`daten/energie/reiter_diagramme.json`); Stufen-Diagramme speichern den letzten Wert der Minute. Zahlen mit Dezimalkomma („21,5“) werden wie im MK4 gelesen.
- **Alle Verlaufsdiagramme mit 1 h · 6 h · 12 h · 24 h · 48 h · 72 h:** Übersicht, Solar, Lastspitzen, Wärmepumpe, eigene Diagramme in Solar/Heizung und Reiter Diagramme. Die Verläufe von Solar, Lastspitzen und Wärmepumpe werden dafür jetzt 72 h statt 24/48 h aufbewahrt; die Zeitachse beschriftet passend zum Zeitraum (10 min … 12 h, ausgerichtet auf die Ortszeit).
- **Reiter Solar:** „Abgleich Reiter Solar ↔ Übersicht“ steht jetzt unter der Solaranlage statt ganz oben.
- **Reiter Heizung:** Die Felder unter den Diagrammen sind gleichmäßig verteilt – Kacheln der Wärmepumpe lückenlos in drei Spalten, „Wärmepumpe kurz“ und „Elektrische Leistung“ sowie die Fußbodenheizungen je Wohnung gleich breit und gleich hoch.
- **Einstellungen → Messstellen klar gegliedert:** eigene, nummerierte und farbig abgesetzte Bereiche für Grundeinstellungen, Zähler & Hauptmessstellen, Wohnungen, Verbraucher & Geräte, Eigene Messstellen, Rohrtemperaturen und Fußbodenheizung – je Bereich mit kurzer Erklärung und Anzeige „x von y aktiv“.
- **README** komplett überarbeitet.
- Offline-Build-Kit v1.0.1 (führt die neuen Tests mit aus).

## 1.15.3 – 2026-12-14

- **Anlagenschema – auch kleine Verbraucher animiert:** Leitungen und Kreise werden jetzt ab 3 W aktiv (vorher erst ab 25 W, z. B. ein Gerät mit 16 W blieb grau). Gegen Flackern schaltet eine Leitung erst ab, wenn ihr Wert 15 Sekunden lang unter 2 W bleibt – kurze Sprünge auf null (Shelly-Werte nur alle 5 s, berechnete Restwerte) lassen also weiterhin nichts blinken.

## 1.15.2 – 2026-12-13

- **Anlagenschema – Animation der Messstellen-Leitungen:** Die Leitungen hinter einem Unterzähler teilten sich Teilstücke; die graue Grundlinie einer später gezeichneten Leitung verdeckte dort die Animation der anderen. Jetzt gibt es je Unterzähler eine eigene Sammelschiene in seiner Farbe (mit seinem Gesamtwert) und davon je Messstelle einen eigenen Abzweig – keine überlappenden Teilstücke mehr. Zusätzlich werden alle Grundlinien zuerst und alle animierten Linien darüber gezeichnet.
- **Weniger eckig:** Abzweige und Sammelschienen (auch die Verbraucher am WP-Zähler) haben abgerundete Ecken.

## 1.15.1 – 2026-12-13

- **Anlagenschema:** Der unterste Kreis wurde abgeschnitten, wenn der letzte Unterzähler versetzte Messstellen hatte (z. B. eine Messstelle + virtueller Rest eine halbe Zeile tiefer). Die Höhe richtet sich jetzt nach dem tiefsten Kreis einschließlich versetzter Messstellen und Beschriftung – im Haushalts- und im WP-Zweig.

## 1.15.0 – 2026-12-13

- **Anlagenschema, Haushaltszweig – Messstellen versetzt:** Die Messstellen hinter einem Unterzähler (Wohnung, Allgemeinstrom, Verbraucher am WP-Zähler) stehen jetzt in zwei Spalten im halben Zeilenabstand versetzt. Ihre Leitungen laufen über eine senkrechte Sammelschiene; die der rechten Spalte zwischen den Kreisen der linken hindurch. Das Schema wird dadurch deutlich niedriger.
- **Virtueller Rest hinter jedem Unterzähler:** Hat ein Unterzähler eigene Messstellen – auch der virtuelle Allgemeinstrom –, steht dahinter zusätzlich ein gestrichelter Kreis „Rest (virtuell)“: Wert des Zweigs minus seine Messstellen, also der nicht einzeln erfasste Verbrauch dort.

## 1.14.0 – 2026-12-12

- **Messstellen im Allgemeinstrom:** Neue Auswahl beim Strang einer Geräte-Messstelle: „im Allgemeinstrom (Teil des Rests, Vertrag Haushalt)“. Solche Messstellen (z. B. Treppenhausbeleuchtung, Heizungspumpe, Außenlicht) stehen im Anlagenschema rechts hinter dem Knoten Allgemeinstrom. Der Allgemeinstrom-Knoten zeigt dann den gesamten Allgemeinstrom (Haushalt − Wohnungen und andere Unterzähler); der erfasste Teil wird darin aufgeschlüsselt, im Energiefluss bleibt der ungemessene Rest als „Allgemeinstrom“ stehen. Name des Rests wie eingestellt.

## 1.13.1 – 2026-12-12

- **Anlagenschema und Energiefluss flackern nicht mehr:**
  - Beim Aktualisieren wird das Bild nicht mehr neu aufgebaut; nur geänderte Werte, Farben und Zustände werden in die bestehenden Elemente übernommen. Animationen laufen ungestört weiter, nichts blitzt auf.
  - Leitungen und Kreise schalten mit Hysterese: an ab 25 W, aus erst unter 8 W. Shelly-Messwerte kommen nur alle 5 s; berechnete Restwerte (Haushalt/Allgemeinstrom, Bezug je Vertrag) springen dazwischen kurz um null – das ließ Leitungen bisher ständig an- und ausgehen.
  - Das Bild behält immer denselben Aufbau (z. B. Text „lädt/entlädt“ und „Bezug/Einspeisung“ sind immer vorhanden, nur leer), damit kein Neuaufbau ausgelöst wird.

## 1.13.0 – 2026-12-12

- **Eigene Messstellen frei hinzufügen:** Unter Einstellungen → Messstellen → „Eigene Messstellen“ mit „+ Messstelle hinzufügen“ bis zu 12 weitere MQTT-Messstellen anlegen (Name, Topic, JSON-Feld, Faktor, Gruppe) und mit „entfernen“ wieder freigeben. Sie erscheinen wie alle anderen Verbraucher im Anlagenschema, im Energiefluss, in den Bereichen, in Verbrauch/Kosten, in den Gruppen und per MQTT (`energie/verbraucher/freiN_w`).
- **Strang im Anlagenschema:** Für jede Geräte-Messstelle (eigene, Ladepunkte, Klima, Waschmaschinen, Trockner, E-Fahrräder) gibt es jetzt eine Auswahl „Strang im Anlagenschema“: an der Hausverteilung (Vertrag Haushalt), am WP-Zähler parallel zur Wärmepumpe (Vertrag Wärmepumpe) oder in Wohnung 1/2 (hinter deren Zähler, wird dort abgezogen). Ersetzt die bisherigen zwei Felder „Zweig / Vertrag“ und „Hängt in“.
- Anlagenschema: Verbraucher am WP-Zähler überlagern die Beschriftung „Wärmepumpe“ nicht mehr.

## 1.12.0 – 2026-12-12

- **Fußbodenheizung (Homematic IP): eigene Topics je Regler.** Unter Einstellungen → Messstellen → Fußbodenheizung gibt es die Tabelle „Eigene Topics je Regler“ (Name, Topic des Reglers, Wohnung; bis 8 Regler, vorbelegt mit je einer Zeile für Wohnung 1 und 2). Das Topic kann mit oder ohne „/json“ eingetragen werden; ausgewertet werden die JSON-Nachricht des Geräts, JSON direkt auf dem Topic sowie Einzelwerte darunter (…/ventil_3, …/bad/ventil). Sobald ein Topic eingetragen ist, werden nur diese Regler abonniert und – in dieser Reihenfolge – angezeigt; alle Felder leer = automatische Erkennung über das Basis-Topic wie bisher. Eingetragene Regler ohne Nachricht erscheinen mit „wartet auf Daten“.
- Konfiguration: `energie.heizung.regler` = `[{"name", "topic", "wohnung"}]`.

## 1.11.2 – 2026-12-12

- **Heizung → Anlage:** Die Rohrtemperaturen werden kleiner dargestellt und stehen jetzt neben der Leitung (darüber bzw. darunter) statt auf ihr – die Animation auf den Leitungen bleibt vollständig sichtbar. Die Kennzeichnung „VL“/„RL“ an den Leitungen zwischen Außen- und Inneneinheit entfällt (Vor-/Rücklauf ergibt sich aus Lage und Farbe, Name im Tooltip).

## 1.11.1 – 2026-12-11

- **Eigene Diagramme: Einheit je Linie.** Jede Linie kann eine eigene Einheit bekommen (leer = Standard-Einheit des Diagramms). Je Einheit zeichnet das Diagramm eine eigene Skala: die erste links, weitere rechts in der Farbe ihrer Linie. Legende und Tooltip zeigen die Werte mit der jeweiligen Einheit.

## 1.11.0 – 2026-12-11

- **Eigene Diagramme aus MQTT** (Einstellungen → Diagramme): je Diagramm Reiter (Solar oder Heizung), Titel, Einheit und bis zu 6 Linien aus MQTT-Topics (JSON-Feld, Faktor, Farbe). Aufzeichnung als Minutenmittel für 72 h (`daten/energie/diagramme.json`); Anzeige in Solar bzw. Heizung direkt unter dem bisherigen Verlauf mit 6/24/48/72 h, aktuellen Werten in der Legende (ein-/ausblendbar) und Tooltip. API: `GET /api/diagramme?bereich=…&stunden=…`, `POST /api/diagramme`.
- **Verträge mit Preisbestandteilen:** „Preisbestandteile einzeln eintragen“ – Netznutzungsentgelt, Konzessionsabgabe, Stromsteuer, Offshore-Netzumlage, KWKG-Umlage, StromNEV-Umlage, weitere Beschaffungskosten, Sonstiges (ct/kWh brutto) sowie Anbietergebühr (€/Monat), Netzentgelte und Messstellenentgelte (€/Jahr). Mehrere Zeiträume mit Stichtag „gültig ab“ (z. B. ab 1.1.2027). Dynamischer Arbeitspreis = Börsenpreis × (1 + MwSt) + Summe der Bestandteile; Grundpreis tagesgenau je Zeitraum (Kosten, Monate, MQTT).
- **Kosten: „Woher kam der Strom?“ je Gruppe** – für jede Gruppe ein eigenes Panel mit dem Energiefluss des oben gewählten Zeitraums und darunter je Monat die Herkunft (PV, Speicher, Netz je Vertrag) als Balken. `/api/monate` liefert je Gruppe `quellen`.
- **Gruppen werden zuverlässig angezeigt:** eingetragene Gruppen erscheinen in der Monatsauswertung immer – auch in Monaten ohne erfassten Verbrauch ihrer Messstellen (vorher fehlten sie dann ganz); nach dem Speichern der Messstellen wird die Monatsauswertung neu geladen; in der Verbrauchstabelle steht die Gruppe als Kennzeichen hinter dem Bereich.

## 1.10.1 – 2026-12-11

- **Einstellungen → Messstellen:** Auswahlfelder „Netzleistung im Energiefluss“ und „Unterzähler im Schema“ werden wieder im Dashboard-Design dargestellt (vorher Standard-Auswahlfeld des Browsers, zu breit und überlappend); kürzere Beschriftungen, damit Eingabefelder auf einer Höhe stehen.
- **Anlagenschema kompakter:** Zeilenabstand 78 → 66, weniger Leerraum oben und zwischen WP- und Haushaltszweig; die Höhe ist auf eine Bildschirmhöhe begrenzt (Seite minus Kopfbereich), das Schema wird dann insgesamt verkleinert. Namen von Wohnungen mit Geräten stehen jetzt rechts oberhalb der Leitung statt unter dem Kreis (keine Überlagerung mit der nächsten Zeile).

## 1.10.0 – 2026-12-11

- **Anlagenschema: Unterzähler hinter dem Haushalt.** Neue Einstellung unter Einstellungen → Messstellen → „Anlagenschema · Unterzähler“: „parallel an der Hausverteilung“ (wie bisher) oder „hinter dem Haushalt + virtueller Zähler für den Rest“. Bei der zweiten Variante zeigt der Haushalt-Knoten den ganzen Haushaltszweig; dahinter hängen die Unterzähler (z. B. Wohnung EG/OG, mit ihren Geräten rechts daneben) und ein gestrichelt gezeichneter **virtueller Zähler** = Haushalt − Unterzähler.
- Der Name des Rests ist einstellbar (Standard „Allgemeinstrom“) und gilt dann überall – Energiefluss, Bereiche, Verbrauch und Gruppen.
- Konfiguration: `energie.schema` = `{"unter_hinter_haushalt": false, "rest_name": "Allgemeinstrom"}`.

## 1.9.0 – 2026-12-11

- **Übersicht → Anlagenschema: Stromanbieter.** Über dem Netz-Knoten stehen die beiden Verträge (Haushalt und Wärmepumpe) mit Anbietername, dem gerade bezogenen Strom und dem aktuellen Preis in ct/kWh. Eine animierte Leitung je Anbieter führt zum Netz; der Anbieter, über den gerade Strom kommt, ist farbig hervorgehoben. Die Aufteilung folgt der Kaskade nach Messkonzept 8 (Wärmepumpen-Vertrag bis zum Verbrauch am WP-Zähler, Rest über den Haushaltsvertrag).

## 1.8.1 – 2026-12-10

- **Heizung → Anlage: Trinkwasser als Kreislauf.** Kaltwasser läuft unten in den Speicher (mit Absperr-/Rückflussverhinderer-Symbol und Fließpfeil), Warmwasser oben heraus zu den Zapfstellen (Wasserhahn-Symbol), die Zirkulation zweigt vor den Zapfstellen ab und läuft als animierte Ringleitung über die Zirkulationspumpe (Pumpensymbol mit Fließrichtung) zurück in die Speichermitte. Die Temperaturen stehen weiterhin direkt an den jeweiligen Leitungen.

## 1.8.0 – 2026-12-10

- **Rohrtemperaturen an der Wärmepumpe:** sieben neue MQTT-Messstellen (°C) – Wärmepumpe Vorlauf/Rücklauf, Heizung Vorlauf/Rücklauf, Zirkulation, Kaltwasser, Warmwasser. Je Fühler Topic, JSON-Feld, Faktor und Korrektur in K (±20 K, für Anlegefühler). Unplausible Werte (außerhalb −40…130 °C) werden verworfen; Fühler, die nur alle paar Minuten senden, gelten bis 5 min als aktuell.
- **Reiter Heizung → Anlage:** Die Werte stehen direkt an den Rohren – VL/RL zwischen Außen- und Inneneinheit, Vor-/Rücklauf des Heizkreises, mit Spreizung Δ K. Neu am Warmwasserspeicher: Leitungen für Warmwasser, Zirkulation und Kaltwasser mit ihren Temperaturen (nur sichtbar, wenn einer dieser Fühler eingerichtet ist; das Anlagenbild nutzt dann die volle Breite). Tooltip mit Name und Alter des Messwerts.
- Messstellen-Simulator: `--rohre`.

## 1.7.1 – 2026-12-10

- **Anlagenschema: Animation läuft flüssig.** Zwei Ursachen für die Sprünge behoben:
  - Das Schema wird bei jeder Abfrage (alle 3 s) neu gezeichnet; dabei startete die Strich-Animation jedes Mal von vorn. Jetzt laufen alle Linien auf einer gemeinsamen Zeitachse weiter (Phase wird beim Neuzeichnen übernommen).
  - Der Animationsweg passte nicht zum Strichmuster der dickeren Schema-Linien (28 px Weg bei 18 px Muster) – dadurch zusätzlich ein kleiner Sprung bei jedem Durchlauf (1,1 s). Eigene Animation mit genau zwei Musterlängen (36 px).

## 1.7.0 – 2026-12-10

- **Verlauf (Übersicht):** Strompreise beider Verträge als gestrichelte Stufenlinien mit eigener Achse (ct/kWh, rechts außen); Tooltip zeigt die Preise mit.
- **Besser unterscheidbare Farben** in allen Verlaufsdiagrammen: eigene Verlaufspalette (gelb, türkis, orange, violett, blau, hellgrau, grün, pink), Linien etwas dicker; Verbraucherfarben so gewählt, dass gleichartige Verbraucher (1/2) verschiedene Farbtöne haben; Preisdiagramm in den Preisfarben des Verlaufs; Wärmepumpen-Diagramm: Heizleistung hellgrau statt fast gleich wie Heizstab.
- **Neue MQTT-Messstellen:** 2 Waschmaschinen, 2 Trockner, 2 E-Fahrräder. Jedes Gerät (auch Klima/Ladepunkte) kann „in Wohnung 1/2“ hängen: Es steht im Anlagenschema rechts neben seiner Wohnung, und sein Verbrauch wird vom Wohnungszähler abgezogen (keine Doppelzählung; der Vertrag folgt der Wohnung).
- **Gruppen:** Jede verbrauchende Messstelle (WP innen/außen, Wohnungen, Geräte) bekommt optional eine Gruppe. Reiter Kosten → „Monatlicher Verbrauch je Gruppe“: Balkendiagramm und Tabelle je Monat mit kWh, Netzkosten (Arbeitspreis) und Eigenversorgungsanteil; „ohne Gruppe“ fasst den Rest zusammen. Die Zuordnung wirkt rückwirkend. API: `monate[].gruppen`.
- Messstellen-Simulator: `--geraete` (Waschmaschine, Trockner, E-Fahrrad je Wohnung).

## 1.6.0 – 2026-12-10

- **Übersicht und Reiter Solar stimmen überein:** Die Netzleistung im Energiefluss wird standardmäßig aus WP-Zweig − Huawei-Zähler berechnet. PV, Speicher, Wechselrichter und Haushaltszweig stammen damit aus demselben Modbus-Abruf wie im Reiter Solar; vorher wurde der Zähler am Netzanschluss (MQTT, anderer Messzeitpunkt) mit den Modbus-Werten gemischt, wodurch Hausverbrauch und Aufteilung kurzzeitig abwichen. Umschaltbar unter Einstellungen → Messstellen → „Netzleistung im Energiefluss“ (`energie.netz_quelle`: `huawei` | `z1`).
- **Shelly Solaranlage als Gegenprobe:** Ist der Wechselrichter per Modbus verbunden, wird der Shelly mit der Wirkleistung verglichen; bei mehr als 150 W bzw. 15 % Unterschied erscheint ein Hinweis. Weicht der Zähler am Netzanschluss stark vom berechneten Wert ab (> 500 W / 30 %), ebenfalls.
- **Reiter Solar: neuer Abgleich** oben – PV, Speicher, Wechselrichter, Shelly, Hausverbrauch, Netz und Einspeisung in beiden Sichten nebeneinander, mit Erklärung. Wichtigster gewollter Unterschied: Der Wechselrichter zählt Strom, der aus dem Haushaltszweig zur Wärmepumpe fließt, als Einspeisung.

## 1.5.0 – 2026-12-10

- **Energiefluss · woher → wohin:** Unter dem Diagramm zeigt eine eigene Zeile den Anteil der eigentlichen Solaranlage (PV-Module):
  - „Solaranlage (PV) gibt ab“: Leistung bzw. Energie und ihr Anteil am gesamten Energiefluss
  - „PV-Strom geht an“: Aufteilung auf Verbraucher, Speicher, Einspeisung und Verluste
  - „Verbrauch gedeckt aus PV“: Anteil des Verbrauchs direkt aus PV, zusätzlich mit Speicher und aus dem Netz
  - gilt für „Jetzt“ (Leistung) und „Heute“ (Energie)

## 1.4.0 – 2026-12-10

- **Energiefluss bleibt nach einem Wechsel der Ansicht nicht mehr stehen:**
  - In der Einstellung „Heute“ wurde das Diagramm bisher nur beim Anklicken gezeichnet und danach nie aktualisiert – jetzt wird es in beiden Einstellungen bei jeder Abfrage neu gezeichnet.
  - Beim Wechsel auf die Übersicht, beim Zurückkehren in den Browser-Tab und wenn die App wieder in den Vordergrund kommt, werden sofort neue Daten geholt.
  - Eine hängende Abfrage (z. B. nach Ruhezustand von Handy/Browser) wird nach 6 s abgelöst, auch wenn der Browser die Timer angehalten hatte.
  - Im Kopf des Energieflusses steht die Uhrzeit des angezeigten Stands.
  - Braucht der Server für `/api/data` länger als 1 s, steht ein Hinweis im Protokoll.
- **Fußbodenheizung je Wohnung getrennt:** Jeder Regler wird in den Einstellungen einer Wohnung zugeordnet („gehört zu Wohnung …“). Im Reiter Heizung hat jede Wohnung einen eigenen Bereich mit ihrem Namen, Ø Ventilöffnung, Stromverbrauch der Wohnung (falls Unterzähler aktiv) und ihren Zonen. Nicht zugeordnete Regler erscheinen getrennt mit Hinweis. Neu in der Konfiguration: `energie.heizung.wohnung`.

## 1.3.0 – 2026-12-09

- **Übersicht:** Anlagenschema steht jetzt über dem Energiefluss „woher → wohin“.
- **Heizung:** „Wärmepumpe · alle Daten“ steht ganz oben.
- **Anlagenschema neu aufgebaut, ohne Überlagerungen:** oben Netz – Zähler – WP-Zähler – Wärmepumpe (innen/außen rechts daneben), darunter der Haushaltszweig mit Huawei-Zähler, Hausverteilung, Wechselrichter, PV, Speicher und den Verbrauchern untereinander. Feste Zeilenabstände, Beschriftungen rechts neben den Knoten, „lädt/entlädt“ unter dem Speicher.
- **Verbraucher am WP-Zähler** (Zweig „am WP-Zähler, parallel zur Wärmepumpe“) hängen im Schema neben der Wärmepumpe am Verteilpunkt hinter dem WP-Zähler, nicht mehr hinter ihr. Die Kennzahl „Wärmepumpe“ und `energie/leistung/waermepumpe_w` zeigen nur noch die Wärmepumpe selbst; neu `energie/leistung/wp_zaehler_w` (ganzer Zweig) und `energie/herkunft/wp_zaehler/…`. Im Reiter Heizung erscheint zusätzlich „WP-Zähler gesamt“.
- **Fußbodenheizung verständlicher:** Erklärung der automatischen Erkennung in den Einstellungen; je erkanntem Aktor eigener Name, „anzeigen“ (ausblenden möglich), Topic, Modell, Raum und die Zonen mit eigenem Namen und aktuellem Ventilwert.

## 1.2.0 – 2026-12-09

- **Neue Gliederung in Reiter:** Übersicht · Kosten · Solar · Heizung · Einstellungen. Die eigenen Schaltflächen für Solar und Wärmepumpe entfallen.
  - **Solar** ist ein Reiter (Übersicht, Smart-Laden, Steuerung, Werte der Solaranlage).
  - **Wärmepumpe** ist komplett im Reiter **Heizung** (Kurzüberblick, Fußbodenheizung und darunter alle Daten: Übersicht, Energie, Werte).
  - **Verbrauch** steht jetzt im Reiter **Kosten** (Zeitraum, je Bereich, Herkunft, Zähler, letzte Tage, Preise, Monate je Anbieter).
- **Alle Einstellungen unter „Einstellungen“**, in Abschnitte unterteilt: Allgemein, MQTT, Messstellen (inkl. Topic-Suche und Fußbodenheizung), Verträge, Solaranlage (inkl. Freigabe der Steuerung mit PIN), Wärmepumpe (inkl. Token), Import, Protokoll. Solar und Wärmepumpe haben keine eigenen Einstellungsseiten mehr.
- **Zwei Klimaanlagen** als zusätzliche Messstellen per MQTT (Zweig Haushalt oder hinter dem WP-Zähler).
- **Energiefluss und Anlagenschema übereinander** in voller Breite.
- **Anlagenschema** passt seine Höhe automatisch an die Zahl der Verbraucher an, Linien dicker.
- **Verlauf bis 72 h** (Übersicht).
- **Energiefluss hängt nicht mehr:** Abfragen überlappen nicht, brechen nach 8 s ab und werden neu versucht; sind die Daten älter als 15 s, erscheint ein Hinweis mit dem Alter. (Hauptursache war der in 1.1.0 behobene Verbindungsfehler.)
- Eingebettete Bereiche melden ihre Höhe selbst (kein innerer Scrollbalken), PIN-Dialoge erscheinen im sichtbaren Bereich, Links öffnen im Hauptfenster. Die Seiten /solar/ und /wp/ sind weiterhin direkt aufrufbar.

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
