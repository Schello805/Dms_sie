# Code-Struktur und Änderungen an der Oberfläche

- `dms/catalog_views.py`: Dokumententabelle, Filter, Sortierung und JSON-Antworten beim Nachladen. `PAGE_SIZE` legt die Blockgröße fest.
- `dms/catalog_columns.py`: zentrale Definition der Überschriften und erlaubten SQL-Sortierausdrücke. Neue sortierbare Spalten hier eintragen; keine SQL-Ausdrücke aus Request-Parametern übernehmen.
- `dms/services.py`: Datenbankzugriffe und Dokumentenberechtigungen. Vollständige Tabelle und nachgeladene Zeilen verwenden dieselbe Sichtbarkeitsprüfung.
- `dms/templates/dms/base.html`: Seitenrahmen. Navigation und Meldungen sind eigene Includes (`navigation.html`, `toasts.html`).
- `dms/templates/dms/document_rows.html`: gemeinsames Zeilentemplate für erste Seite und Lazy Loading.
- `dms/static/dms/app.css`, `branding.css`: Layout und Branding; Reihenfolge der Stylesheets beibehalten.
- `dms/static/dms/app.js`: Toasts und Benutzermenü.
- `dms/static/dms/catalog.js`: progressive Erweiterung der serverseitigen Seitennavigation.
- `dms/ui_assets.py`: explizite Allowlist für diese vier lokalen UI-Dateien. Funktioniert auch direkt mit Gunicorn ohne separaten Static-Webserver. Neue Dateien müssen hier freigegeben werden. Dokumentablage niemals darüber ausliefern.

Die Asset-URLs liegen unter `/assets/ui/`. Die bestehende Cache-Middleware verhindert veraltete UI-Dateien. Die Datensicherung nimmt Templates und Assets automatisch mit auf.

## Prüfung

Die PostgreSQL-Tests prüfen auch Filter, Sortierung, Seitengrenzen, Sichtbarkeit von Entwürfen und die Asset-Allowlist. Nach Änderungen zusätzlich im Browser prüfen: Anmeldung, Benutzermenü, Toast-Schließen und die Dokumententabelle. Lazy Loading hat einen manuellen Ladebutton; ohne JavaScript bleibt der normale Seitenlink erhalten.

## Konten und Betrieb ab 0.3.0-dev

- `accounts.py` / `account_views.py` / `account_forms.py`: lokale Konten und Passwortwechsel; Datenbankmutationen über die begrenzten Funktionen aus Migration 0015, keine direkten Auth-Tabellenrechte für den Webdienst.
- `worklist.py`: gemeinsame QMB-Aufgaben und Glockenzähler, inklusive Review-Vorlauf.
- `health.py`: lokale Worker-/Sicherungsindikatoren und Hinweise bei knappem Speicher. Keine externe Alarmierung.
- `comparison.py`: berechtigungsgeprüfter Vergleich von Metadaten, Zuordnungen und Dateiprüfsummen.
- `catalog-state.js`: Filter-/Scroll-Rückkehr pro Tab, ohne Dokumentinhalte oder Formularwerte zu speichern.
- `DynamicHostMiddleware`: geprüfte IP-Literale/Servernamen im DHCP-Betrieb; keine beliebigen fremden DNS-Hosts.

## Stammdaten ab 0.4.0-dev

- `masterdata.py`: erlaubte Entitäten, Rollenprüfung und begrenzte Datenbankoperationen.
- `master_forms.py` / `master_views.py`: Formulare, Listen, Statusfilter und Rollenoberflächen.
- `db/016_masterdata.sql`: Aktivstatus, Kategorieanzeigenamen, dauerhafter Normnutzungsnachweis und auditierte Schreibfunktionen.
- `test_masterdata.py`: fachliche Grenzen, Datenbankrechte und UI-Endpunkte.

## Dienste und Qualität ab 0.5.0

- `services.py`: kompatible öffentliche Fassade und kleine gemeinsame Datenbank-/Audit-Helfer.
- `catalog_service.py`: Sichtbarkeit, Suche, Sortierung und Tabellenabfrage.
- `document_service.py`: Dokumente, Entwürfe, Revisionen und Dateizuordnungen.
- `workflow_service.py`: bestehende Prüfzyklen, periodische Reviews und Aufgaben.
- `access_service.py`: Zugriff, Historie, Rückzug und Archivierung.
- `capabilities.py`: einheitliche UI-Berechtigungen; nur innerhalb eines Requests gecacht.
- `simple_workflow.py` und Migration 0022: explizit protokollierte Direktfreigabe eigener QMB-Dokumente.
- `.github/workflows/quality.yml`: Backend, JavaScript, statische Checks und Browsertests.
- `scripts/ci_prepare.py` / `tests/browser/run.py`: ausschließlich synthetische CI-Daten und CI-Browserläufe.
- `profile_catalog`: read-only Planmessung ohne sensible SQL-/Dokumentausgabe.

Releases werden erst nach erfolgreichen Anwendungs- und Installationstests als Tag veröffentlicht.
Migrationen werden nicht umgeschrieben. Bei Fehlern nach einer Migration wird die geprüfte
zusammengehörige Sicherung wiederhergestellt, statt blind alten Code gegen neues Schema zu starten.

## Prozessabfragen und Demo-Aktualisierung ab 0.18.1

- `processes.visible_ids()`: schlanke öffentliche Sichtbarkeit für Übergaben. Dieselben
  Regeln wie `nodes(False)`, einschließlich aktiver/veröffentlichter Vorfahren und Demo-Anzeige.
- `processes.decode_payload()`: gemeinsame Normalisierung von JSONB-Rückgaben der Datenbankadapter.
- `process_turtle.py`: getrennte BPMN-Kantenanalyse, sichere Nachbarsuche und öffentliche Übergabedaten.
- `bpmn_views.py`: Verantwortlicher und Turtle verwenden dieselbe ermittelte Angabe.
- `demo_process_io.py`: getrennte Auswahl geeigneter Demoprozesse, Ergänzung leerer Felder
  und Prüfung unveränderter Diagramme. Diagramme werden gemeinsam gelesen; optimistische
  Versionskontrolle und atomare Transaktion bleiben für Schreibzugriffe maßgeblich.
- Regressionstests vergleichen beide Sichtbarkeitsabfragen und begrenzen die spezifischen
  Verantwortlichen-/Diagrammabfragen, ohne die gesamte Seiten-Abfrageanzahl festzuschreiben.

## Turtle und freigegebene Kennzahlendefinitionen ab 0.19.0

- `process_views.TurtleSectionForm` / `turtle_edit`: erlaubte Felder je Bereich, signierter
  Änderungsstand und Vergleich unter derselben Prozessbaum-Sperre wie Prozessschreibzugriffe.
- `process_controls.turtle_summary`: maximal drei aktuelle interne Kennzahlen für QMBs;
  Leser erhalten ausschließlich ausdrücklich ausgewählte Definitionen aus der Prozess-Lesefassung.
- `db/035_turtle_kpi_snapshots.sql`: ersetzt die Prozessspeicherfunktion unter unveränderter
  Signatur. Bei Veröffentlichung werden aktive Kennzahlen einschließlich Definition und Revision
  datenbankseitig übernommen; vom Aufrufer mitgelieferte Snapshots werden verworfen.
  Laufende Messwerte bleiben in `process_measurements` mit ihrer damaligen Definition.
- `test_turtle_edit.py`: Bereichsbearbeitung, parallele Änderungen, Snapshot-Veröffentlichung,
  fehlende/veraltete Messwerte und Trennung öffentlicher Definitionen von internen Messwerten.

## Handbuch-Landkarte ab 0.20.0

- `handbook_processes.py`: separates optionales Demo-Rezept, Standorte und explizite
  Beispielübergaben; drei erweiterte BPMN-Unterprozesse bilden die Prozessgruppen.
- `processes.GROUPS` und `nodes()`: Prozessgruppe aus veröffentlichten Metadaten,
  bei leerer Auswahl über die sichtbaren Vorfahren geerbt. Die Gruppierung ist kein Hierarchielevel.
- `handbook_processes.open_structure()`: sichert eine bisher automatische Lesefassung,
  erhält vorhandene Zeichnungen und öffnet das neue Modell als prüfbaren Editorstand.
- `bioc`-DI-Farben bleiben im BPMN erhalten; die Oberfläche überschreibt die Farben
  der Handbuch-Elemente nicht mit der allgemeinen Linkfarbe.
- `test_handbook_processes.py`: Katalog, Gruppen, Standortangaben, Diagrammfarben,
  idempotente Ergänzung, Entwürfe, eigene Zeichnungen, Berechtigungen und geerbte Gruppen.
