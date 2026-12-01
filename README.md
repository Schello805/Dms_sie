# Dokumentenmanagementsystem für das IMS

Lokales Dokumentenmanagement für das integrierte Managementsystem im Unternehmen.
Planungsumfang: etwa 800 Benutzer, 30 Abteilungen und 1.000 Dokumente.
Die Anwendung verwendet Django 5.2 und PostgreSQL ab Version 16.

## Aktueller Entwicklungsstand: einfache Demo-Prozesshierarchie

Die Prozesslandkarte zeigt drei neutrale Bereiche: Management-, Kern- und
Unterstützungsprozesse. Doppelklick auf einen Prozess öffnet die nächste Ebene.
Fertigung enthält Herstellung und Montage von RVM-Automaten sowie von Vending-Automaten;
darunter folgen Planung, Bauteilherstellung, Montage und Prüfung. Service bleibt ein
separater Kernprozess. IT führt zu Betrieb und Wartung der IT-Infrastruktur mit Netzwerk,
Servern, Arbeitsplätzen und Datensicherung sowie weiteren Unterprozessen.

Die Landkarte und alle Teilprozesse sind im normalen BPMN-Editor bearbeitbar.
Demo-Prozesse lassen sich über Verwalten ein- und ausblenden. Bei Updates ergänzt
`sync_demo_processes` eine bereits vorhandene Handbuch-Demo; ohne bestehende Demo
werden keine Daten angelegt. Nur exakt unveränderte generierte Demo-Zeichnungen werden
aktualisiert. Eigene Zeichnungen, Arbeitsstände und Inhalte bleiben erhalten.

Alle Management-, Kern- und Unterstützungsprozesse der Demo besitzen mindestens eine
erste Unterebene. Turtle-Beispiele ergänzen Input, Output, Zuständigkeiten, Arbeitsmittel,
Methoden und Erfolgskriterien. Veröffentlichte Demo-Kennzahlendefinitionen enthalten
Formel, Messrhythmus und ausdrücklich beispielhafte Zielwerte; echte Messwerte werden
nicht angelegt. Ergänzungen erfolgen einmalig, bestehende eigene Kennzahlenregister
und spätere Turtle-Bearbeitungen bleiben erhalten.

## Release 0.20.1: Turtle als anatomisch angeordnete Skizze

Die Turtle verwendet eine monochrome Karikatur mit Kopf links beim Input und Schwanz
rechts beim Output. Wer und Womit stehen an den oberen Beinen, Wie und Woran messen
an den unteren. Diese vier Felder besitzen dieselbe Breite und Höhe; längere Inhalte
und Kennzahlen lassen sich innerhalb des Felds scrollen. Der Prozess liegt mittig auf
dem Panzer. Das Motiv bleibt bei 20 % Deckkraft, Schrift und Bedienelemente bei voller
Deckkraft. Auf schmalen Handys werden die Felder zugunsten der Lesbarkeit untereinander
angeordnet. Keine Datenmigration.

Diese Version enthält auch die Handbuch-Prozesslandkarte mit Management-, Kern- und
Unterstützungsprozessen. Die aktuelle vereinfachte Bedienung ist oben beschrieben.

## Release 0.20.0: Handbuch-Prozesslandkarte mit drei Prozessgruppen

Die neuen Demo-Prozesse folgen der bereitgestellten Handbuchabbildung:
Managementprozesse oben, grüne Kernprozesse mit Kunde links/rechts in der Mitte,
Unterstützungsprozesse unten. Sales, Entwicklung, Betrieb und Service sind direkt
anklickbar. Die genannten Management- und Unterstützungsthemen sowie sichtbare
Standortangaben sind enthalten. Unter Betrieb führen Planung, Einkauf, Produktion
und Logistik weiter zu Vending-/RVM-Fertigung und Montage.

Prozessgruppe und Hierarchietiefe sind getrennt. QMBs wählen Management, Kern oder
Unterstützung im Prozessformular; eine leere Auswahl übernimmt die übergeordnete Gruppe.
Eine neue Installation der Demo enthält die Landkarte direkt. Für bestehende Daten:
Prozesse → Verwalten → Handbuch-Prozesslandkarte übernehmen → prüfen → Veröffentlichen.
Bestehende eigene Angaben und Zeichnungen werden erhalten. Ältere Demo-Prozesse bleiben
über die Suche erreichbar; Demo ausblenden wirkt weiterhin auf sämtliche Demo-Daten.
Die detaillierten Abläufe sind Beispiele und müssen fachlich bestätigt werden.
Keine neue Datenmigration.

## Release 0.19.1: Große Turtle-Ansicht mit Schildkrötenmotiv

Die Prozess-Turtle nutzt 96 % der Bildschirmbreite und 94 % der verfügbaren Höhe.
Schließen bleibt im festen Kopf erreichbar; längere Inhalte scrollen innerhalb der Ansicht.
Eine lokal mitgelieferte Schildkrötenillustration mit 20 % Deckkraft bildet den Hintergrund.
Text und Bedienelemente bleiben darüber lesbar und anklickbar. Keine neue Datenmigration.

## Release 0.19.0: Turtle direkt bearbeiten und Kennzahlen integrieren

QMBs bearbeiten einzelne Turtle-Bereiche über den Bearbeiten-Link an jeder Kachel.
Kleine Formulare erhalten die übrigen Angaben und verhindern das Überschreiben bei
parallelen Änderungen. Dokumente lassen sich unter „Wie?“ aus dem DMS zuordnen.
„Woran messen?“ zeigt bis zu drei aktive Kennzahlen mit Ziel, Datum und Messstatus;
Messwerterfassung, Verlauf und weitere Kennzahlen sind direkt erreichbar.

Die Prozessveröffentlichung hält Kennzahlendefinitionen in der unveränderlichen
Prozessrevision fest. Messwerte bleiben separat und QMB-intern. Nur ausdrücklich
markierte Definitionen erscheinen nach Veröffentlichung in der öffentlichen Turtle.
Fehlende, veraltete oder zur früheren Definition gehörende Messwerte werden gekennzeichnet.
Migration 0035 wird vom Linux-Updater angewendet; bestehende Prozesse müssen erst
für die Aufnahme ihrer Kennzahlendefinitionen erneut veröffentlicht werden.

## Release 0.18.2: Übergeordneten Prozess im Input anzeigen

Unterprozesse zeigen im linken Input-Bereich ihren veröffentlichten übergeordneten
Prozess als anklickbaren Rücksprung. Der Eintrag erscheint auch ohne BPMN-Verbindung
oder eigenes Diagramm sowie in der Turtle und den Schrittdetails. Vorgelagerte
Ablaufprozesse bleiben separat erkennbar. Entwürfe und ausgeblendete Prozesse werden
nicht als öffentliche Verknüpfung angezeigt. Keine neue Datenmigration.

## Release 0.18.1: Wartbarkeit und schlankere Prozessabfragen

Turtle-Übergaben ermitteln sichtbare Prozess-IDs mit einer gezielten Abfrage statt
den vollständigen Prozessbaum samt Metadaten aufzubereiten. Die Prozessansicht liest
den Verantwortlichen einmal. Die Demo-Aktualisierung lädt ihre bis zu vier betroffenen
Diagramme gemeinsam und trennt Auswahl, Schutz bestehender Angaben und Aktualisierung
in kleine Funktionen. Zusätzliche Regressionstests prüfen Sichtbarkeit und Abfrageanzahl.
Oberfläche und fachlicher Workflow bleiben unverändert; keine neue Datenmigration.

## Release 0.18.0: Abgestimmte Demo-Übergaben

Die 28 Unternehmens-Demoprozesse für Vending, RVM und Service besitzen passende
Inputs und Outputs. Produktionsabläufe verbinden Planung, Einkauf, Fertigung und
Endprüfung; verknüpfte Eingangs-/Ausgangsereignisse zeigen Übergaben über
Unterprozessgrenzen. Der Output des Vorgängers passt zum Input des nächsten Prozesses.
Neue Demos enthalten diese Angaben direkt. Für vorhandene Demos: als QMB unter
Prozesse → Verwalten → Demo-Übergaben ergänzen. Die Aktion füllt leere freigegebene
Angaben und aktualisiert unveränderte generierte Produktions-/Montagediagramme.
Eigene Werte, Zeichnungen, Entwürfe, deaktivierte und reale Prozesse bleiben erhalten.
Wiederholtes Ausführen erzeugt keine zusätzlichen Revisionen bereits aktueller Stände.

## Release 0.17.0: Input und Output neben dem Diagramm, direkter Drilldown

In der Leseansicht stehen Input und vorgelagerte Prozesse links, Output und nachgelagerte
Prozesse rechts neben der Zeichenfläche. Die Prozessnamen führen direkt zur jeweiligen
Prozessansicht. „Input / Output“ blendet die Bereiche bei Bedarf aus; kleine Bildschirme
zeigen sie kompakt einklappbar. Die vollständige Turtle bleibt zusätzlich verfügbar.
Doppelklick auf ein verknüpftes Kästchen öffnet den Unterprozess direkt. Im Editor wird
die Bearbeitung des Unterprozesses geöffnet; Bezeichnungen lassen sich rechts ändern.
Ein einfacher Klick zeigt weiterhin die Schrittdetails. Auch ein Doppeltipp funktioniert in beiden Ansichten; eine Ziehbewegung öffnet keinen Prozess.

## Release 0.16.0: Prozess-Turtle und sichtbare Übergaben

„Prozess-Turtle“ zeigt Input, Output, Verantwortliche, Ressourcen, Methoden und
Erfolgskriterien kompakt am jeweiligen Prozess. Beim Anklicken eines verknüpften
Kästchens sind Input und Output auch direkt in den Schrittdetails sichtbar.
Vorgelagerte Prozesse erscheinen mit ihrem veröffentlichten Output, nachgelagerte
mit ihrem Input. Die Zuordnung verwendet veröffentlichte BPMN-Ablaufverbindungen;
Hierarchiezuordnungen erzeugen keine zeitlichen Vorgänger. Verzweigungen werden
berücksichtigt, versteckte Prozesse und unveröffentlichte Zeichnungen nicht durchlaufen.
Der QMB pflegt die optionalen Angaben im Bereich „Prozess-Turtle“ der Prozessbearbeitung.
Die Daten gehören zur bestehenden versionierten Prozessbeschreibung; keine Migration nötig.

## Release 0.15.1: Einzelne Kästchen mit Maus und Touch verschieben

Im Editor sind „Kästchen verschieben“ und „Ansicht verschieben“ jetzt ausdrücklich
umschaltbar. Ein Touchbeginn auf einem Kästchen verwendet im Auswahlmodus die
Verschiebefunktion des BPMN-Modellierers, statt eine Ansichtsgeste auszulösen.
Die seitlichen Eigenschaften öffnen sich während eines Touch-Ziehens nicht über
dem Ziel. In der Lesefassung führt ein direkter Hinweis in die Bearbeitung.

## Release 0.15.0: Zusammenhängende Unternehmensstruktur

Die Unternehmensübersicht beginnt mit Betrieb der Firma → Generieren von Umsatz →
Verkauf von Vending-Automaten / Verkauf von RVM-Automaten / Service. Unter beiden
Verkaufszweigen folgen Auftragsklärung, Produktion und Auslieferung. Unter Produktion
liegen Produktionsplanung, Einkauf, Fertigung/Montage und Endprüfung, darunter weitere
Arbeitsprozesse. Bis zu 16 Ebenen ermöglichen den vollständigen Drilldown.
Als QMB: Prozesse → Verwalten → Unternehmensstruktur öffnen. Dies ergänzt fehlende
Beispielprozesse und lädt die Übersicht zunächst lokal im Editor. Speichern und
Veröffentlichen erfolgen ausdrücklich; vorhandene Zeichnungen werden nicht automatisch ersetzt.
Die früheren Fachprozesse bleiben über „Unternehmen führen und unterstützen“ erreichbar.
Schwebende Kontextsymbole sind im normalen Editor ausgeblendet. Die feste Formenleiste
enthält auch Entfernen; weitere BPMN-Werkzeuge bleiben über „Weitere Formen“ verfügbar.

## Release 0.14.0: Bearbeitbare Prozesslandkarte und vertikale Abläufe

Der QMB öffnet die Landkarte und jeden Prozess direkt über „Diagramm bearbeiten“.
Die sichtbare Formenleiste enthält Prozessschritt, Entscheidung als Raute, Start und Ende.
Kästchen sind verschiebbar; Verknüpfungen und Positionen werden als Arbeitsstand oder
unveränderliche Veröffentlichung gespeichert. Unter Werkzeuge → Ausrichten lässt sich
auch ein bestehender Ablauf von oben nach unten anordnen und bei Bedarf rückgängig machen.
Neue automatisch erzeugte Landkarten und neue Demodiagramme verlaufen vertikal.
Bestehende eigene Zeichnungen werden nicht automatisch überschrieben.

## Release 0.13.1: Lesbare, zentrierte Prozessübersicht

Die Landkarte wird anhand der sichtbaren Diagrammelemente eingepasst und zentriert.
Die automatische Ansicht passt sich Größenwechseln an; unbrauchbare gespeicherte
Kameraansichten werden verworfen. Eine kompakte gemeinsame Werkzeugzeile und eine
Prozentanzeige mit 100-Prozent-Aktion lassen mehr Platz für das Diagramm.
Die erzeugte Prozesslandkarte ist dichter angeordnet; gespeicherte BPMN-Inhalte bleiben erhalten.

## Release 0.13.0: Prozessschritte mit mehreren DMS-Dokumenten

Jeder Schritt kann eine Kurzbeschreibung, einen Prozessverweis und mehrere Dokumente
enthalten. Die Dokumentauswahl bietet Suche und Filter sowie den regulären DMS-Upload
innerhalb des Dialogs. Ungespeicherte Zeichnungen bleiben dabei erhalten. Dokumententwürfe
sind im Arbeitsstand zulässig; eine Datenbankprüfung verhindert die Veröffentlichung
mit fehlenden, deaktivierten oder nicht freigegebenen Dokumenten.

## Release 0.12.2: Grundformen direkt auf die Zeichenfläche ziehen

Prozessschritt, Entscheidung, Start und Ende lassen sich mit gedrückter Maustaste aus
der Formenleiste auf das Diagramm ziehen. Die vorhandene Bedienung per Formklick und
anschließendem Platzieren bleibt als Alternative zum Ziehen verfügbar. Vorschau, Einrasten,
Abbruch mit Escape und Rückgängig werden vom bestehenden BPMN-Modellierer übernommen.

## Release 0.12.1: Typische Industrieprozesse als Demo

Der optionale Demokatalog umfasst 18 Bereiche und 162 Prozesse über alle vier Ebenen,
einschließlich Produktionsplanung, Teilefertigung, Instandhaltung, Lager, Personal, IT,
Energie/Umwelt, Controlling, Arbeitsschutz und Dokumentenlenkung. Fertige Flussdiagramme
ermöglichen den Drilldown. Bestehende Demobestände ergänzt der QMB unter
**Prozesse → Verwalten → Industrie-Demos ergänzen**; eigene Änderungen, deaktivierte
Prozesse und die gewählte Demo-Sichtbarkeit bleiben erhalten.

## Release 0.12.0: Einfach zeichnen und Verknüpfungen suchen

Beschriftete Grundformen für Prozessschritt, Entscheidung, Start und Ende vereinfachen das
Zeichnen. Ein Suchdialog verbindet jeden Schritt mit einem IMS-Prozess und/oder einem
freigegebenen Dokument. Rückgängig und Wiederholen bleiben ebenso verfügbar wie die
erweiterte BPMN-Palette und der BPMN-Import und der BPMN-/SVG-Export.

## Release 0.11.2: Einheitliche Darstellung der Module

Dokumentenübersicht und Prozesse verwenden dieselbe kompakte Navigation, Logo- und
Footergröße sowie dieselbe Überschriftengröße. Der Wechsel der Module wirkt dadurch
nicht mehr wie ein Wechsel des Seitenzooms. Der Diagrammzoom bleibt unabhängig bedienbar.

## Release 0.11.1: Prozessarbeitsplatz auf einer Bildschirmhöhe

Die Prozessansicht nutzt die verfügbare Bildschirmhöhe: kompakter Kopf und Fuß, feste
Werkzeugbereiche und eine Diagrammfläche im verbleibenden Platz. Informationen und Historie
öffnen in einem Fenster; Eigenschaften und Prüfhinweise scrollen bei Bedarf innerhalb ihrer
Bereiche. Auch Smartphone-Hoch- und Querformat werden geprüft.
Details: [Release 0.11.1](docs/releases/v0.11.1.md).

## Release 0.11.0: Ruhiger lesen und gezielt bearbeiten

Ein Klick wählt einen Prozessschritt und öffnet kompakte Details. Unterprozesse und Dokumente
werden anschließend gezielt geöffnet; die PDF-/TXT-Vorschau bleibt am Prozess. Zoom, Position
und Schrittauswahl werden beim Zurückgehen wiederhergestellt. Suche, Legende und Hervorhebung
helfen beim Lesen. QMBs erhalten Ausrichtungshilfen und anklickbare Modellierungshinweise.
Details: [Release 0.11.0](docs/releases/v0.11.0.md).

## Release 0.10.0: Diagramme statt Prozesskarten

Die Prozesslandkarte und alle Prozesse öffnen direkt als anklickbare Diagramme.
Ein Klick oder Tippen führt zum Unterprozess oder zur aktuellen freigegebenen Dokumentfassung.
Der BPMN-Editor kann beide Verknüpfungen je Element speichern. Kompakte Werkzeuge, lesbarer
Startzoom, Vollbild und eine an den Inhalt angepasste Höhe verbessern die mobile Darstellung.
Details: [Release 0.10.0](docs/releases/v0.10.0.md).

## Release 0.9.1: Fertige Demo-Flussdiagramme

Alle 72 Sielaff-Demoprozesse erhalten beim Anlegen veröffentlichte BPMN-Beispieldiagramme.
Demo-Karten öffnen direkt die Flussansicht; ein Doppelklick auf untergeordnete Prozesse
führt durch alle vier Ebenen. Bestehende Installationen ergänzen fehlende Diagramme als
QMB über **Demo-Flussdiagramme ergänzen**. Gespeicherte Diagramme und Arbeitsstände werden
nicht überschrieben. Details: [Release 0.9.1](docs/releases/v0.9.1.md).

## Release 0.9.0: BPMN-Editor mit Import und Export

Jeder Prozess kann ein BPMN-2.0-Diagramm erhalten. QMBs bearbeiten Aufgaben, Ereignisse,
Gateways, Pools und Verbindungen grafisch. Arbeitsstände und veröffentlichte Lesefassungen
sind getrennt. BPMN-Dateien lassen sich importieren und exportieren; SVG-Export ist ebenfalls
enthalten. Diagrammelemente können mit bestehenden IMS-Prozessen verknüpft werden.
Die Bibliothek wird lokal ausgeliefert. Details: [Release 0.9.0](docs/releases/v0.9.0.md).

## Release 0.8.0: Prozessrisiken, Kennzahlen und optionale Sielaff-Demo

QMBs pflegen Risiken, Maßnahmen, Restbewertungen und Prozesskennzahlen direkt am Prozess.
Messwerte behalten die zum Erfassungszeitpunkt gültige Zieldefinition; Korrekturen bleiben
nachvollziehbar. Diese Informationen sind ausschließlich intern für QMBs sichtbar.
Eine optionale Sielaff-Demo mit 72 Prozessen kann per Klick angelegt und global ausgeblendet
werden. Die Beispiele sind keine bestätigten Unternehmensprozesse oder Zertifizierungsnachweise.
Details und Update: [Release 0.8.0](docs/releases/v0.8.0.md).

## Release 0.7.0: Prozesslandkarte mit vierstufigem Drilldown

Neuer Kernbereich „Prozesse“: Kernprozess → Hauptprozess → Einzelprozess → Arbeitsprozess.
Klickbare Karten und Breadcrumbs führen durch alle Ebenen. Prozesse erhalten eine
Beschreibung, Verantwortliche, Eingaben, Ergebnisse, Rollen sowie Dokument- und Normbezüge.
QMBs pflegen Arbeitsstände und veröffentlichen unveränderliche Revisionen. Leser sehen
aktive veröffentlichte Zweige; geschützte Dokumente behalten ihre eigenen Zugriffsregeln.
Details: [Release 0.7.0](docs/releases/v0.7.0.md).

## Release 0.6.3: Übersichtliche QMB-Verwaltung

Die Verwaltung bündelt ihre Funktionen in drei Bereiche: Dokumente, Organisation sowie
Prüfung und Aufbewahrung. Doppelte Links entfallen. Die Fristentabelle ist aufklappbar;
bei Eingabefehlern bleibt sie geöffnet. Berechtigungen und Speicherlogik bleiben erhalten.

## Release 0.6.2: Speicherarme und robustere Downloads

Originale und Nachweise werden nach vollständiger SHA-256-Prüfung aus einer privaten,
dateibasierten Momentaufnahme ausgeliefert. Der Webprozess puffert den Dokumentinhalt nicht mehr
vollständig. Abgeleitete PDFs werden ebenfalls dateibasiert ausgeliefert; ein gemeinsamer
Renderer-Lock und begrenzter Rendererspeicher reduzieren Lastspitzen im LXC.
Downloadfehler erscheinen mit Anfrage-ID im technischen Fehlerprotokoll. Im PDF-Betrachter
steht zusätzlich „Original herunterladen“ zur Verfügung.
Details und Betriebsdiagnose: [Release 0.6.2](docs/releases/v0.6.2.md).

## Release 0.6.1: Dokumentenart filtern

Die Dokumentenübersicht bietet für alle Rollen einen Filter nach Dokumentenart.
Der Statusfilter entfällt. Dokumentenart, Abteilung, Normausgabe und Direktsuche sind
mit Sortierung und Lazy Loading kombinierbar. Alte Statusparameter beeinflussen die
Übersicht nicht mehr. Details: [Release 0.6.1](docs/releases/v0.6.1.md).

## Release 0.6.0: Einfache Leseansicht und zuverlässige IMS-Abläufe

Die Abteilung steht als eigene sortierbare Spalte in der Dokumentenübersicht und bleibt
separat filterbar – einschließlich Direktsuche und Lazy Loading. Zugewiesene Kenntnisnahmen
sind direkt in der Übersicht und im PDF-Betrachter erreichbar; Änderungsinformationen
lassen sich dort aufklappen. Der QMB kann Dokumentverantwortung gesammelt übertragen und
ein Dokumentenregister für Audits exportieren. OCR verarbeitet gescannte PDF-Seiten im
Hintergrund; temporäre, eindeutig abgewiesene SMTP-Sendungen erhalten begrenzte Wiederholungen.
Optionale angemeldete Lesefreigabe, ClamAV-Anbindung und eine geprüfte zweite Sicherungskopie
sind vorbereitet. Bestehende Dokumente bleiben standardmäßig ohne Anmeldung lesbar.
Details, technische Grenzen und Betriebseinrichtung: [Release 0.6.0](docs/releases/v0.6.0.md).

## Release 0.5.10: Nummernübersicht und Sichtbarkeit direkt am Dokument

QMBs erreichen „Alle Dokumentnummern“ direkt neben der Dokumententabelle oder über
„Verwaltung“. Das Register zeigt aktuelle und frühere Nummern einschließlich deaktivierter
Dokumente, mit Suche, Filtern und Zählern. Deaktivieren und Reaktivieren sind direkt in
„Bearbeiten / Details“ möglich; die Entwurfsbearbeitung bietet ebenfalls Deaktivieren.
Details: [Release 0.5.10](docs/releases/v0.5.10.md).

## Release 0.5.9: Dokumentenart als eigene Tabellenspalte

Die Dokumentenübersicht zeigt die Dokumentenart in einer eigenen sortierbaren Spalte
zwischen Dokument und Autor. Die bisherigen Spalten Freigabe und Status entfallen;
diese Angaben bleiben in den Dokumentdetails verfügbar.
Details: [Release 0.5.9](docs/releases/v0.5.9.md).

## Release 0.5.8: Überarbeitete Dokumentansicht „Bearbeiten / Details“

Die Dokumentansicht bündelt Status, Hauptaktionen, Fristen, Dateien und Vorschau.
Bearbeitung, Freigabe, Revision und Review sind direkt erreichbar. Normzuordnungen,
Prüfhistorie, Änderungsprotokoll sowie Rückzug/Archivierung sind aufklappbar.
Details: [Release 0.5.8](docs/releases/v0.5.8.md).

## Release 0.5.7: Hilfe und übersichtliche Dokumentbearbeitung

Die über den Footer erreichbare Hilfe erklärt die Funktionen für Leser, Autoren,
QMB und IT-Admins. Die eigene Bearbeitungsansicht bündelt Metadaten, Tagesgültigkeit
und Zuordnungen und bietet eine Seitenleiste mit Nummernänderung, Dateien und Freigabe.
Details: [Release 0.5.7](docs/releases/v0.5.7.md).

## Release 0.5.6: Änderbare eindeutige Dokumentnummern

Die Dokumentnummer ist ein bearbeitbares Pflichtfeld. Eine Nummer wird vorgeschlagen
und beim Speichern auf Eindeutigkeit geprüft. Verantwortlicher Autor und QMB können sie
nachträglich unter „Dokumentnummer ändern“ anpassen, auch nach einer Freigabe.
Der bestehende Link und die technische Dokument-ID bleiben unverändert. Frühere Nummern
bleiben für andere Dokumente gesperrt. Details: [Release 0.5.6](docs/releases/v0.5.6.md).

## Release 0.5.5: Gültigkeit ohne Uhrzeit

Gültigkeitsangaben verwenden reine Kalendertage. Formulare, Detailansicht,
Historie und Versionsvergleich zeigen das Datum ohne Uhrzeit. Bestehende
Freigabe- und Audit-Zeitstempel bleiben erhalten.
Details und Update: [Release 0.5.5](docs/releases/v0.5.5.md).

## Release 0.5.4: Freigegebene Dokumente ohne Anmeldung lesen

Alle aktuellen freigegebenen Fassungen sind ohne Anmeldung in der Übersicht,
Volltextsuche, PDF-Vorschau, über Dauerlinks und zum Download verfügbar. Das gilt
unabhängig von Klassifizierung und Abteilungszuordnung. Nicht freigegebene Arbeitsstände,
Bearbeitung, Freigaben, Nachweisverwaltung und Systemeinstellungen bleiben geschützt.
Details und Update: [Release 0.5.4](docs/releases/v0.5.4.md).

## Release 0.5.3: Konsistenter QMB-Freigabeprozess

Ein QMB kann auch eine eigene bereits eingereichte Fassung ausdrücklich freigeben,
etwa nach einer späteren Rollenzuordnung. Diese Fassungen erscheinen in Aufgabenliste
und Glocke. Vorherige Prüfentscheidungen bleiben unverändert; die Übernahme zur
Direktfreigabe wird gesondert protokolliert. Details: [Release 0.5.3](docs/releases/v0.5.3.md).

## Release 0.5.2: Gleichmäßig ausgerichtete Formularfelder

Eingabefelder und Filter sind auf gleicher Höhe ausgerichtet. Gemeinsame Zeilen für
Beschriftung, Eingabe und Hinweise verhindern Versätze durch mehrzeilige Texte.
Details und Update: [Release 0.5.2](docs/releases/v0.5.2.md).

## Release 0.5.1: Freigaben, Dokumentnummern und kompakte Filter

Eigene QMB-Entwürfe lassen sich über **Jetzt freigeben** direkt zum Freigabebereich
öffnen. Die Glocke lädt offene Aufgaben regelmäßig nach. Neue Dokumentnummern werden
mit gepflegtem Art-Kürzel und global fortlaufender ID vergeben. Unter
**Verwaltung → Vergebene Dokumentnummern** kann der QMB Dokumente deaktivieren und
reaktivieren; vergebene Nummern bleiben dauerhaft gesperrt. Bestehende Nummern werden
nicht geändert. Die Such- und Filterleiste ist kompakter.

Ablauf, Nummernregeln und Update: [Release 0.5.1](docs/releases/v0.5.1.md).

## Release 0.5.0: Qualitätssicherung und QMB-Direktfreigabe

**Ab 0.5.0 werden eigene QMB-Uploads direkt genehmigt.** Die frühere Forderung nach einem
zweiten QMB für diese Uploads ist damit ersetzt. Eigene Revisionen werden nach dem Bearbeiten
explizit direkt freigegeben; Autoren ohne QMB-Rolle behalten den bisherigen Prüfablauf.

Automatische PostgreSQL-/JavaScript-/Browsertests, gemeinsame Berechtigungsabfragen,
aufgeteilte Dienste und eine effizientere Tabellenabfrage sichern die Weiterentwicklung ab.
Details, Änderung des Freigabeprozesses und reproduzierbares Update über einen festen Tag:
[Release 0.5.0](docs/releases/v0.5.0.md).

## Aktueller Stand

- Der Code und der Linux-Installer sind in [Schello805/Dms_sie](https://github.com/Schello805/Dms_sie) veröffentlicht.
- Neuinstallation, HTTP-Zugriff, Hintergrunddienste, tägliche Sicherung und Update mit vorheriger Sicherung wurden auf Ubuntu 24.04 erfolgreich [in GitHub Actions geprüft](https://github.com/Schello805/Dms_sie/actions/runs/42077086586).
- **Die Installation auf dem Zielsystem läuft laut Rückmeldung des Betreibers.** Das ist kein noch offener Entwicklungspunkt.
- Der Dokumentenworkflow wurde automatisiert und zusätzlich mit lokalen Konten praktisch geprüft; Details im [Prüfbericht](docs/workflow-review-2026-11-05.md).
- Die fachliche Betriebsabnahme und die tatsächlich im Unternehmen verbindlichen Normausgaben legt der Betreiber fest. Eine laufende Installation allein ist keine abgeschlossene fachliche Abnahme.

## Installation und Updates

Unterstützt werden Ubuntu 24.04 LTS und Debian 13 mit systemd, auch im Proxmox-LXC.
Den Installer **im Linux-Server/LXC**, nicht auf dem Proxmox-Host, ausführen.
Der gewählte Betrieb verwendet intern **HTTP**. PostgreSQL und Gunicorn bleiben auf Loopback.

Als root ausführen. Es wird keine feste IP benötigt oder vergeben; DHCP bleibt unverändert:

```bash
apt-get update
apt-get install -y curl python3 ca-certificates
curl -fsSL https://raw.githubusercontent.com/Schello805/Dms_sie/main/scripts/install_linux.py -o install-dms.py
python3 install-dms.py --repo https://github.com/Schello805/Dms_sie.git
```

Erste Anmeldung: Benutzer `admin`; das zufällig erzeugte Passwort steht nur auf dem Server:

```bash
cat /etc/ims-dms/initial-admin-password
```

Update als root:

```bash
curl -fsSL https://raw.githubusercontent.com/Schello805/Dms_sie/main/scripts/install_linux.py -o /tmp/install-ims-dms.py
python3 /tmp/install-ims-dms.py --update
```

[Ausführliche Installationsanleitung](docs/github-installation.md): Voraussetzungen,
private Repositories, weitere Benutzer, Services, Sicherungen und Fehlerbehandlung.
Die Installer-Tests auf GitHub prüfen Ubuntu 24.04; daraus folgt keine vollständige Abnahme aller Debian-/LXC-Konfigurationen.

## Bedienung und Rollen

| Rolle | Funktionen |
|---|---|
| Leser | Dokumentenübersicht, freigegebene Dokumente ansehen und herunterladen; überfällige Reviews blenden Dokumente nicht aus. |
| Autor | Hochladen, eigenen Entwurf in der Tabelle sehen, bearbeiten, Freigabe anfordern und neue Revisionen beginnen. |
| QMB | Aufgaben über die Glocke, unabhängige Prüfung, Freigabe oder begründete Rückgabe; fachliche Verwaltung. Mehrere QMB-Konten sind möglich. |
| IT-Admin | Systemeinstellungen, SMTP, Logo, Systeminformationen und Rollenzuordnung. Keine fachlichen Dokumentenrechte allein durch die Adminrolle. |

Autoren, QMB und Admin werden unter **Admin-Einstellungen → Benutzer und Rollen** zugeordnet.
Regulär angelegte Konten erhalten Leserrechte als Grundrolle. Ein Konto kann mehrere Rollen besitzen;
Selbstprüfung und Selbstfreigabe bleiben gesperrt.
Die alten technischen Rollen-/Qualifikationsfelder bleiben für historische Nachweise erhalten,
sind aber keine zusätzlichen auswählbaren Benutzerrollen. Eine gesonderte Freigaberolle
„QMB-Abteilungsleitung“ gehört nicht zum aktuellen Drei-Rollen-Modell.

### Dokumentenablauf

1. Autor lädt Metadaten und Datei gemeinsam hoch: **Als Entwurf hochladen** oder **Hochladen und an QMB senden**.
2. Nach Einreichung ist der Stand gegen Bearbeitung gesperrt. Ein unabhängiger QMB erhält eine Aufgabe.
3. Der QMB sieht Dateien und Metadaten und entscheidet über **Freigabe** oder **Ablehnung mit Bemerkung**.
4. Bei Rückgabe erscheint die Bemerkung direkt am Entwurf und als Autorenaufgabe. Nach Korrektur kann erneut eingereicht werden.
5. Mit Freigabe beginnt die Kategoriefrist, standardmäßig **24 Monate**. Erstupload, Wirksamkeitsdatum, Freigabedatum und letztes Review werden getrennt geführt.
6. Ein erfolgreiches periodisches Review verlängert die Frist ab Prüftag. Erforderliche Überarbeitung bleibt als Handlungsbedarf sichtbar; Rückzug/Archivierung erfolgen ausdrücklich und mit Begründung.
7. Bei einer neuen Major-/Minor-Revision bleibt die bisherige Freigabe bis zur Wirksamkeit des Nachfolgers verfügbar. Danach erhalten Leser die neue aktuelle Fassung.

Der QMB verwaltet Kategorienfristen, Aufbewahrungsmetadaten, logische Aufbewahrungsorte und Erinnerungsregeln unter **Verwaltung**.
Die IT pflegt SMTP und Benutzerkontakte. Vorab- und Fälligkeitserinnerungen gehen an den verantwortlichen Autor und die aktiven zuständigen QMBs; Wiederholungs- und Zugriffsprüfungen verhindern unberechtigten oder doppelten Versand.

### Zugriff ohne Anmeldung

Die Startseite ist die Dokumentenübersicht, keine Weiterleitung zum Login.
Standardmäßig sind aktuelle freigegebene Dokumente ohne Anmeldung sichtbar und können
angesehen und heruntergeladen werden. Der QMB kann einzelne Dokumente unter „Dokumentzugriff“
auf angemeldete Personen mit bestehender Leseberechtigung beschränken. Die Klassifizierung
allein ändert die anonyme Lesefreigabe nicht.
Nicht freigegebene Arbeitsstände, Bearbeitung und Verwaltung bleiben rollenabhängig geschützt.

## Bereits implementiert

- Sortierbare Dokumententabelle, Volltextsuche, Filter und Lazy Loading in Blöcken von 30 Dokumenten; Berechtigungen gelten auch beim Nachladen.
- Private Dateiablage, SHA-256-Integritätsprüfung, Major-/Minor-Versionen, eingefrorene Freigabestände und ergänzende Audit-Ereignisse.
- Dokumentbezogene Personen-/Gruppenzugriffe; vertrauliche Dokumente erfordern zusätzliche ausdrückliche Freigaben. Benannte QMBs besitzen den vorgesehenen zentralen Prüfzugriff.
- Normreferenzen je Version, Geltungsbereich nach Abteilungen, periodische Reviews sowie Rückzug und Archivierung ohne Wiederbelebung alter Fassungen.
- Lokale PDF-/TXT-Vorschau und zusätzliche PDF-Lesefassungen für Office-Quellen. Dauerhafte Links und QR-Codes führen zur aktuellen Freigabe.
- Volltextextraktion aus TXT, textbasierten PDFs, DOCX, XLSX und ODT. Formeln und Makros werden nicht ausgeführt.
- Konfigurierbare SMTP-Erinnerungen mit Warteschlange, Wiederholungsregeln und Versandprotokoll.
- Austauschbares Logo/Favicon, Softwareversion im Footer, Toast-Meldungen und Benutzermenü mit Rollen.
- IT-Fehlerprotokoll, Systeminformationen und gespeicherte AD-/LDAP-Anschlussparameter.
- Konsistente Datenbank-/Dateisicherungen mit Prüfsummen, passendem Quellstand und technischer Restore-Prüfung. Der Linux-Installer ergänzt geschützte Wiederherstellungsgeheimnisse.

Zielgruppen und versionsgebundene Kenntnisnahmen sind über Dokumentdetails konfigurierbar.
Angemeldete betroffene Mitarbeiter sehen ihre Aufgaben direkt in der Dokumentenübersicht
und im PDF-Betrachter. Zuweisungen entstehen bei Freigabe und beim Öffnen der Übersicht;
ein zusätzlicher Portal-Worker ist dafür nicht erforderlich. Das Nachweisregister bleibt
in der Fachansicht für berechtigte Konten verfügbar.

## Neu: Benutzerverwaltung, QMB-Arbeitsliste und Betriebsüberwachung

[Ausbaustufe 0.3.0-dev und Prüfstand](docs/priority-release-0.3.0.md).

- IT-Admins können lokale Benutzer direkt anlegen, Konten aktivieren/deaktivieren und Passwörter zurücksetzen. Benutzer können ihr eigenes Passwort ändern. Bestehende Sitzungen werden bei Deaktivierung oder Passwortwechsel beendet; Änderungen werden ohne Passwortdaten auditiert.
- Die QMB-Arbeitsliste und Glocke berücksichtigen Freigabeanfragen sowie bevorstehende/überfällige Reviews gemäß dem konfigurierten Vorlauf. Eigene Dokumente bleiben von unabhängigen Prüfaufgaben ausgeschlossen.
- Die IT sieht Lebenszeichen der Worker, den Nachweis der letzten Sicherung und Hinweise bei knappem Speicher. Lokale Hinweise ersetzen keine externe Alarmierung.
- Versionsvergleich für Metadaten, Norm-/Abteilungszuordnungen und Dateiprüfsummen; kein visueller PDF-Inhaltsvergleich.
- Rückkehr zur Tabelle behält Filter, Sortierung und Scrollposition pro Tab. Ungespeicherte Formulare warnen beim Verlassen. Tabellenkopf und Dokumentnummer bleiben beim Scrollen sichtbar.
- Der Installer fragt bei interaktiver Neuinstallation nach dem Domainnamen; leer bedeutet lokalen IP-Zugriff. Automatisiert sind `--host` oder `--non-interactive` erforderlich. Er legt keine Netzwerkkonfiguration an. Wechselnde IP-Adressen funktionieren; zusätzliche DNS-Namen sind optional über `--host` angebbar.

## Einheitliche Pflichtfeldanzeige (0.4.9-dev)

Pflichtfelder tragen ein Sternchen an der Beschriftung. Eine gemeinsame Formularbasis übernimmt
die Kennzeichnung anhand der tatsächlichen Felddefinition, auch bei Login und dynamischen
Feldern. Optionale, versteckte oder deaktivierte Felder bekommen keinen Stern. Die vorhandene
Validierung bleibt unverändert. Allgemeine Begründungen bleiben optional.

## Lesbare Dauerlinks und übersichtlicher Upload (0.4.8-dev)

Dauerlinks enthalten Dokumentenart und Nummer, z. B. `/d/arbeitsanweisungen/aa-it-001/`.
Sie werden einmal beim Anlegen bzw. beim Update für Bestandsdokumente gespeichert und bleiben
bei Revisionen oder späteren Umbenennungen unverändert. Alte numerische Links funktionieren
weiterhin. Umlaute werden vereinheitlicht; bei einer Kollision nach Normalisierung wird eine
feste Dokument-ID ergänzt. Zugriffsrechte und Rückzug gelten für beide Linkformen. Tabellenlinks
und neu erzeugte QR-Codes verwenden die lesbare Adresse.

Der Upload ist in Dokumentzuordnung (Art/Nummer), Datei und Zuständigkeit sowie ausklappbare
weitere Angaben gegliedert. Pflichtfelder bleiben sichtbar; Fehler öffnen die weiteren Angaben.
Die Abschlussaktionen bleiben beim Scrollen am Formularende erreichbar. Entwurf und unabhängige
QMB-Freigabe behalten denselben fachlichen Ablauf.

## Direktsuche und Lazy Loading (0.4.7-dev)

Die Dokumentensuche aktualisiert die Tabelle ab drei Zeichen nach 300 ms Tipp-Pause.
Leeren des Suchfelds setzt die Textsuche zurück. Filter und Sortierung werden ohne kompletten
Seitenwechsel übernommen. Abgebrochene/veraltete Anfragen können neuere Treffer nicht ersetzen.
Weitere Treffer werden beim Scrollen in Blöcken von 30 Dokumenten nachgeladen; ein manueller
Ladebutton bleibt verfügbar. Ohne JavaScript funktionieren Filter und Seitennavigation weiterhin.

Offline-JavaScript-Regressionstest: `node tests/test_catalog_live.cjs`.

## Dokumentenübersicht und Dokumentenarten (0.4.6-dev)

- QMB: **Verwaltung → Abteilungen verwalten** bzw. **Dokumentenarten / Kategorien verwalten**. Anlegen, Bearbeiten, Deaktivieren und Reaktivieren sind möglich; historische Zuordnungen bleiben erhalten.
- Dokumentenart und Kategorie verwenden dieselbe bestehende Stammdatenliste einschließlich Reviewfristen. Standardwerte: Arbeitsanweisungen, Handbücher, Normen, Prozessbeschreibungen, Richtlinien, Vorlagen. Die Auswahl ist alphabetisch sortiert und steht im Upload vor der Dokumentnummer.
- Die Dokumentnummer enthält keinen automatisch angehängten Versionsstand; Major/Minor werden separat geführt. Vorhandene Nummern bleiben unverändert.
- Die Übersicht enthält den verantwortlichen **Autor** (sortierbar) und **Dokumentlink**. Der Link `/documents/<Dokument-ID>/current/` öffnet nach Anmeldung die aktuell wirksame, berechtigte Freigabe. Er bleibt bei neuen Revisionen unverändert; zurückgezogene Dokumente werden darüber nicht freigegeben.
- Eigene bisherige Kategorien und belegte ältere Arten bleiben erhalten. Nicht belegte zusätzliche Standardarten SOP/Betriebsanweisung werden deaktiviert und können durch den QMB reaktiviert werden.

## Änderungsgründe überall optional (0.4.5-dev)

Allgemeine Begründungen und Änderungsbeschreibungen sind in allen Bereichen optional:
Dokumentänderungen und Revisionen, Stammdaten, Gruppen, Systemeinstellungen, Logos,
Aufbewahrung, Prüfbegründungen und Benutzerverwaltung. Ohne Eingabe protokolliert das System
„Keine zusätzliche Begründung angegeben.“; Ausführender, Aktion und Zeitpunkt bleiben erhalten.
Pflichtentscheidungen, Berechtigungen, Bestätigungen und die Rückmeldung bei Ablehnung bleiben
bestehen. Freitext wird zentral über `audit_text.py` verarbeitet; vorhandene Audit-Einträge
werden nicht verändert.

## Kompaktere Oberfläche und eindeutige Rollenanzeige (0.4.3-dev)

Kopfzeile, Logo, Formulare und Tabellen benötigen weniger Platz. Auf Touch-Geräten bleiben
Bedienelemente mindestens 44 Pixel hoch. Die tatsächlichen Zusatzrollen stehen direkt unter
dem Benutzernamen; „Leser“ wird nur angezeigt, wenn keine Zusatzrolle besteht. Gespeicherte
Rollenänderungen wirken auch bei einer bestehenden Anmeldung beim nächsten Seitenaufruf.

## Upload für Autoren und QMB (0.4.3-dev)

Autoren und aktive QMBs sehen direkt über der Dokumententabelle **Dokument hochladen** (`/new/`). QMBs benötigen dafür
keine zusätzliche Autorenrolle. Sie können ihre Dokumente als Entwurf speichern, bearbeiten und
zur Freigabe senden. Eigene Dokumente müssen durch einen anderen QMB freigegeben werden.
Die QMB-Rolle allein erlaubt keine Bearbeitung fremder Autorenentwürfe.

## Benutzerverwaltung: optionale Begründung (0.4.3-dev)

Bei Benutzeranlage, Profil-/Kontaktänderungen, Rollenänderungen, Aktivierung/Deaktivierung und
Passwortänderungen ist die Begründung optional. Die Aktion, der ausführende Benutzer und der
Zeitpunkt werden weiterhin auditiert. Ohne Freitext wird „Keine zusätzliche Begründung angegeben.“
protokolliert. Pflichtangaben für Dokumentfreigaben und andere fachliche Vorgänge bleiben erhalten.

## Fehlerkorrekturen aus der erneuten Prüfung (0.4.2-dev)

- Der letzte aktive QMB kann über die Benutzerrollenverwaltung nicht mehr entfernt werden; die Datenbankfunktion schützt ebenfalls davor.
- Autoren mit Rechten für einzelne Dokumente sehen ihre Aufgabenglocke, Rückgaben und Autorenrolle. Ein Uploadrecht für neue Dokumente wird dadurch nicht erteilt.
- Eine im Benutzerprofil ergänzte E-Mail-Adresse gibt Erinnerungen mit Fehler „fehlende Adresse“ erneut frei. Bereits versandte oder unklare Sendungen werden nicht wiederholt.
- Nginx erhält den ursprünglichen Host einschließlich Port. Damit bleibt die CSRF-Prüfung auch beim HTTP-Zugriff über einen zusätzlichen Port korrekt.

Prüfumfang und Grenzen: [Fehlerprüfung 0.4.2](docs/error-review-0.4.2.md).

## Proxy-Login-Korrektur (0.4.1-dev)

Hinterlegte Domainnamen werden automatisch als erlaubte HTTPS-Ursprünge für die CSRF-Prüfung
verwendet. Damit funktioniert HTTPS am Reverse Proxy bei internem HTTP, ohne den CSRF-Schutz
abzuschalten. Bestehende Systeme mit dem aktuellen Installer aktualisieren; siehe
[Reverse-Proxy-Hinweise](docs/github-installation.md#https-am-reverse-proxy-und-internes-http).

## Neu: Stammdatenverwaltung (0.4.0-dev)

Unter **Verwaltung → Stammdaten** verwaltet der QMB Kategorien einschließlich Reviewfristen,
Abteilungen, Aufbewahrungsorte, Normausgaben und Kapitelreferenzen. Einträge lassen sich anlegen,
suchen, bearbeiten, deaktivieren und wieder aktivieren. Bestehende Dokumentzuordnungen bleiben erhalten.

Unter **Admin → Gruppen** verwaltet die IT Gruppen, Mitglieder und Leser-/Autorenrechte.
Benutzerprofile können in der Benutzerverwaltung bearbeitet werden; QMB- und Adminrechte werden
weiterhin gezielt einzelnen Konten zugewiesen. Geschützte Altgruppen mit erweiterten Rollen
bleiben bezüglich Mitgliedschaften und Aktivstatus der administrativen CLI vorbehalten.

Bereits im Freigabeverfahren verwendete Normdefinitionen bleiben unveränderlich; neue Ausgaben
werden als neue Einträge angelegt. Physisches Löschen referenzierter Stammdaten ist bewusst
nicht vorgesehen. Änderungen einschließlich Begründung werden auditiert.

Details und Prüfstand: [Stammdatenverwaltung](docs/masterdata.md).

## Noch offen: technische Erweiterungen

Diese Punkte sind tatsächliche fehlende oder unvollständige Funktionen, keine Aussage darüber, ob die Installation läuft:

- [ ] **AD-/LDAP-Anmeldung, SSO und Benutzer-/Gruppensynchronisation.** Die Einstellungsfelder sind vorhanden, aktivieren aber noch keine Verzeichnisverbindung oder Anmeldung.
- [x] **OCR-Anbindung für PDF-Scans.** Linux-Installer installiert Poppler und Tesseract mit Deutsch/Englisch; je Datei maximal 10 Scan-Seiten und ein begrenztes Zeitbudget. Teilverarbeitung wird gekennzeichnet.
- [x] **Optionale ClamAV-Streamprüfung.** Technisch implementiert; Client, Daemon und aktuelle Signaturen müssen betrieblich eingerichtet und die Prüfung aktiviert werden.
- [ ] **Zusätzliche Betriebssystem-Isolation der Dokumentparser.** Ressourcenlimits bestehen bereits; eine weitergehende Parser-Sandbox ist nicht vollständig umgesetzt.
- [ ] **Automatische Verarbeitung von Bounces und Zustellbestätigungen.** SMTP-Annahme/Fehler werden protokolliert; eine SMTP-Annahme beweist keine Zustellung im Postfach.
- [ ] **Kontrollierter Löschvollzug und Bereinigung unreferenzierter Dokumentdateien.** Aufbewahrungsmetadaten und Teile der Nachweisverwaltung bestehen bereits; automatische Dokumentlöschung ist nicht implementiert.

Favoriten und das Nachweisregister bleiben Erweiterungen der Fachansicht. Die einfache Leseransicht
zeigt zugewiesene Kenntnisnahmen nur bei tatsächlichem Bedarf.

## Noch zu prüfen oder einzurichten: Unternehmensbetrieb

Die folgenden Aufgaben werden nicht durch die Softwareinstallation oder den CI-Test erledigt.
Ihr konkreter Stand auf dem Zielserver ist außerhalb der gemeldeten erfolgreichen Installation noch nicht bestätigt:

- [ ] Echte Benutzer, Abteilungen, Autoren-/QMB-/Admin-Zuordnungen und Empfängeradressen prüfen.
- [ ] Kategoriefristen, Aufbewahrungsregeln und das unternehmensspezifische Norm-Mapping fachlich festlegen.
- [ ] Unternehmens-SMTP konfigurieren und Vorab-/Überfälligkeitsmeldungen tatsächlich an Autor und QMB zustellen.
- [ ] Sicherungen auf ein getrenntes Ziel übertragen, Schutz vor Veränderung/Löschung und Aufbewahrung festlegen; Wiederherstellung auf dem Zielsystem abnehmen.
- [ ] Realistische Last-/Parallelitätstests mit dem vorgesehenen Nutzungsprofil durchführen.
- [ ] Den vollständigen Freigabeablauf mit repräsentativen Unternehmensdokumenten fachlich abnehmen.
- [x] Anonyme Lesefreigabe für aktuelle freigegebene Dokumente einschließlich Vorschau und Download umgesetzt; optionale QMB-Beschränkung je Dokument verfügbar.

## Lokale Entwicklung

Einmalig eine virtuelle Umgebung erstellen und die festgeschriebenen Abhängigkeiten installieren:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
.venv/bin/python scripts/dev.py
```

Benötigt Python ab 3.12 und PostgreSQL-Binaries ab Version 16.
Der Starter legt die private Entwicklungsdatenbank unter `.local/postgres` an und startet PostgreSQL
auf `127.0.0.1:55439` sowie die Anwendung auf `http://127.0.0.1:8000/`.
Entwicklungszugänge stehen in `.local/access.txt`; vorhandene Passwörter bleiben erhalten.
Der Linux-Installer legt diese Demo-Konten und Demo-Dokumente **nicht** an.
`.local/`, `.venv/`, `.env` und Dokumentenspeicher sind von Git ausgeschlossen.

### Prüfungen

```bash
.venv/bin/python scripts/manage_local.py check
python3 -m unittest discover -s tests -p 'test_linux_installer.py' -v
```

Die Django-Tests (`manage.py test dms`) benötigen eine **separate PostgreSQL-Testumgebung**
mit CREATEDB. Sie prüfen echte Trigger und Berechtigungen. Nicht gegen eine Produktionsdatenbank ausführen.
Die Service-Datenbankrollen des Linux-Installers haben bewusst kein CREATEDB-Recht.

Neue lokale Produktionskonten werden administrativ angelegt, zum Beispiel:

```bash
sudo ims-dms-manage create_dms_user michael
sudo ims-dms-manage provision_dms michael --role QMB --department '*'
sudo ims-dms-manage create_dms_user autor
sudo ims-dms-manage provision_dms autor --role AUTHOR --department IT --department-name Informationstechnik
```

Migrationen ausschließlich über `manage.py migrate` anwenden, nicht zusätzlich die SQL-Dateien manuell ausführen.
Nach Migrationen müssen die Datenbank-Grants passen; der Linux-Updater erledigt beides.

## Weiterführende Dokumentation

- [Installation von GitHub und Updates](docs/github-installation.md)
- [Betrieb unter Linux / Proxmox LXC](docs/operations.md)
- [Workflow-Prüfung und Fehlerkorrekturen](docs/workflow-review-2026-11-05.md)
- [Aktuelle Oberfläche und historische Portalmodule](docs/employee-portal.md)
- [Normreferenzen](docs/standards.md)
- [Volltextverarbeitung](docs/fulltext.md)
- [E-Mail-Erinnerungen](docs/email-reminders.md)
- [Sicherung und Wiederherstellung](docs/backup.md)
- [Code-Struktur](docs/code-structure.md)

Uploads sind maximal 25 MiB groß. Unreferenzierte Dateien bleiben erhalten und dürfen nicht ungeprüft gelöscht werden.
Dateien liegen nicht in einer öffentlichen MEDIA-Ablage. Bereits heruntergeladene Dateien können nicht zurückgerufen werden.
Datenbank-/Hostadministratoren benötigen zusätzliche betriebliche Kontrollen; der Audit-Trail ersetzt keinen externen Manipulationsschutz.
