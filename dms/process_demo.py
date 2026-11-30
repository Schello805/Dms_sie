"""Optional illustrative Sielaff landscape, never imported by an installation/migration."""
from datetime import date, timedelta
from django.db import transaction
from . import processes, process_controls, demo_diagrams, services as s
from .policies import require_qmb

# Editorial examples; these are not verified internal Sielaff procedures.
BRANCHES = [
 ('Kunden gewinnen und Aufträge klären','Vertrieb',[
  ('Kundenanforderungen klären','Angebot prüfen',['Einsatzort und Automatenkonfiguration aufnehmen','Machbarkeit und Angebot freigeben'],'8.2','Anfrage und Einsatzbedingungen','Abgestimmtes Angebot'),
  ('Auftrag bearbeiten','Auftrag technisch klären',['Auftragsdaten mit Angebot abgleichen','Freigegebenen Auftrag an Planung übergeben'],'8.2','Kundenbestellung','Geklärter Fertigungsauftrag')]),
 ('Automaten und Rücknahmesysteme entwickeln','Entwicklung',[
  ('Produktentwicklung planen','Anforderungen und Entwicklung abstimmen',['Anforderungen an Mechanik und Elektronik festhalten','Entwicklungsprüfungen und Zuständigkeiten planen'],'8.3','Produktidee und Kundenanforderungen','Entwicklungsplan'),
  ('Entwicklung verifizieren und freigeben','Mustergerät bewerten',['Hardware- und Softwarefunktionen am Muster prüfen','Ergebnisse dokumentieren und Änderungen freigeben'],'8.3','Muster und Prüfkriterien','Freigegebener Entwicklungsstand')]),
 ('Material und Komponenten beschaffen','Einkauf',[
  ('Lieferanten steuern','Lieferanten bewerten',['Qualitäts- und Lieferdaten auswerten','Lieferantenmaßnahmen vereinbaren'],'8.4','Lieferdaten und Beanstandungen','Bewerteter Lieferant'),
  ('Beschaffung und Wareneingang sichern','Komponenten annehmen',['Bestellung und angelieferte Teile abgleichen','Prüfergebnis dokumentieren und Teile freigeben'],'8.4','Bestellung und Material','Geprüfte Komponenten')]),
 ('Automaten fertigen und prüfen','Produktion und Qualitätssicherung',[
  ('Montage durchführen','Automat montieren',['Mechanische Baugruppen nach freigegebenen Unterlagen montieren','Elektrik und Software gemäß Auftrag konfigurieren'],'8.5','Freigegebener Auftrag und Komponenten','Montierter Automat'),
  ('Endprüfung und Freigabe durchführen','Automat endprüfen',['Mechanik und elektrische Funktionen prüfen','Funktionsprüfung dokumentieren und Gerät freigeben'],'8.6','Montierter Automat und Prüfvorgaben','Prüfprotokoll und freigegebenes Gerät')]),
 ('Geräte ausliefern und bereitstellen','Logistik',[
  ('Versand vorbereiten','Gerät verpacken',['Geräteidentität und Zubehör abgleichen','Transportschutz und Lieferdokumente prüfen'],'8.5','Freigegebenes Gerät','Versandbereites Gerät'),
  ('Auslieferung koordinieren','Übergabe abschließen',['Liefertermin und Transport abstimmen','Übergabe und Abweichungen dokumentieren'],'8.5','Versandauftrag','Dokumentierte Übergabe')]),
 ('Kunden betreuen und Service leisten','Service',[
  ('Servicefälle bearbeiten','Störung eingrenzen',['Geräte- und Fehlerdaten aufnehmen','Diagnose und Abhilfemaßnahme dokumentieren'],'8.5','Serviceanfrage','Bearbeiteter Servicefall'),
  ('Reklamationen verbessern','Ursachenanalyse durchführen',['Fehlerursache mit Qualitätssicherung bewerten','Korrekturmaßnahme umsetzen und Wirksamkeit prüfen'],'10.2','Beanstandung und Nachweise','Wirksame Korrekturmaßnahme')]),
 ('Qualitätsmanagement führen und verbessern','Geschäftsführung und QMB',[
  ('Qualitätsziele und Prozesse steuern','Managementbewertung vorbereiten',['Prozesskennzahlen und Kundenrückmeldungen bewerten','Ziele, Maßnahmen und Ressourcen beschließen'],'9.3','Kennzahlen und Rückmeldungen','Managemententscheidungen'),
  ('Audits und Verbesserungen steuern','Internes Audit durchführen',['Auditprogramm risikoorientiert planen','Feststellungen verfolgen und Wirksamkeit bewerten'],'9.2','Auditprogramm und Prozessnachweise','Auditbericht und Verbesserungen')]),
 ('Ressourcen und Befähigung bereitstellen','Unterstützende Funktionen',[
  ('Kompetenzen sichern','Qualifizierung organisieren',['Kompetenzbedarf für Montage und Prüfung ermitteln','Unterweisung durchführen und Wirksamkeit bewerten'],'7.2','Aufgaben und Kompetenzbedarf','Nachgewiesene Befähigung'),
  ('Prüfmittel und Infrastruktur sichern','Prüfmittel überwachen',['Prüffrist und Eignung kontrollieren','Prüfmittel freigeben oder sperren'],'7.1.5','Prüfmittelbestand und Fristen','Geeignete freigegebene Prüfmittel')]),
 ('Produktion planen und steuern','Arbeitsvorbereitung und Produktionsplanung',[
  ('Kapazitäten und Materialbedarf planen','Fertigungsauftrag einplanen',['Stückliste, Arbeitsplan und Materialverfügbarkeit prüfen','Maschinen- und Personalkapazität zum Liefertermin abstimmen'],'8.1','Geklärter Kundenauftrag und freigegebene Produktdaten','Abgestimmter Produktionsplan'),
  ('Fertigungsfortschritt steuern','Planabweichung bearbeiten',['Auftragsstatus und Engpässe aus der Fertigung aufnehmen','Prioritäten und Termine mit den Schnittstellen abstimmen'],'8.5','Produktionsplan und Betriebsrückmeldungen','Aktualisierter und kommunizierter Fertigungsablauf')]),
 ('Bauteile und Baugruppen fertigen','Teilefertigung',[
  ('Fertigungsanlagen rüsten','Fertigungsanlauf freigeben',['Freigegebene Zeichnung, Material und Werkzeuge bereitstellen','Maschine rüsten und Erstteil nach Prüfplan bewerten'],'8.5','Fertigungsauftrag, Material und gültige Fertigungsunterlagen','Freigegebener Fertigungsanlauf'),
  ('Teile bearbeiten und überwachen','Fertigungslos prüfen und übergeben',['Bearbeitung nach Arbeitsplan durchführen und Ergebnisse prüfen','Los kennzeichnen, Abweichungen sperren und Gutteile übergeben'],'8.6','Freigegebener Fertigungsanlauf und Prüfplan','Geprüfte und rückverfolgbare Bauteile')]),
 ('Material lagern und intern bereitstellen','Lager und Intralogistik',[
  ('Bestände und Lagerplätze steuern','Material einlagern',['Freigabestatus, Identität und Menge am Wareneingang prüfen','Lagerplatz und Bestandsbuchung nachvollziehbar zuordnen'],'8.5','Freigegebenes Material und Begleitdaten','Identifizierbarer und geschützter Lagerbestand'),
  ('Fertigung mit Material versorgen','Material kommissionieren',['Materialbedarf und Entnahmereihenfolge anhand des Auftrags prüfen','Materialmenge buchen und gekennzeichnet am Arbeitsplatz bereitstellen'],'8.5','Materialabruf und freigegebener Bestand','Vollständig bereitgestelltes Material mit Bestandsnachweis')]),
 ('Anlagen instand halten','Instandhaltung',[
  ('Vorbeugende Instandhaltung planen','Wartungsauftrag durchführen',['Wartungsbedarf, Anlagenzustand und verfügbare Ressourcen prüfen','Wartung nach freigegebenen Vorgaben durchführen und dokumentieren'],'7.1.3','Anlagenbestand, Wartungsplan und Betriebsrückmeldungen','Dokumentierte Wartung und bewerteter Anlagenzustand'),
  ('Anlagenstörungen beheben','Anlage wieder bereitstellen',['Störungsbild aufnehmen und Zuständigkeit für sichere Arbeiten klären','Instandsetzung, Funktionsprüfung und Wiederfreigabe dokumentieren'],'7.1.3','Störungsmeldung und gültige Instandhaltungsunterlagen','Geprüfte und zum Betrieb übergebene Anlage')]),
 ('Personal gewinnen und betreuen','Personalwesen und Führungskräfte',[
  ('Personalbedarf und Besetzung steuern','Neue Mitarbeitende einarbeiten',['Stellenanforderungen und erforderliche Kompetenzen abstimmen','Einarbeitung, Unterweisungen und Befähigungsnachweise koordinieren'],'7.2','Personalbedarf und freigegebene Aufgabenbeschreibung','Eingearbeitete Mitarbeitende mit dokumentierter Befähigung'),
  ('Personalveränderungen begleiten','Aufgaben geordnet übergeben',['Übergabebedarf bei Rollenwechsel oder Austritt feststellen','Aufgaben, Arbeitsmittel und Berechtigungsänderungen nachverfolgen'],'7.1.6','Bestätigte Personalveränderung','Nachvollziehbare Übergabe von Aufgaben und Wissen')]),
 ('IT und Informationssicherheit betreiben','IT und Informationssicherheitsbeauftragte',[
  ('IT-Zugänge und Arbeitsplätze bereitstellen','Berechtigungsantrag bearbeiten',['Rolle, Genehmigung und benötigte Zugriffe prüfen','Freigegebene Berechtigungen vergeben und Umsetzung dokumentieren'],'7.1.3','Genehmigter Zugangs- oder Änderungsantrag','Nachvollziehbar bereitgestellter IT-Zugang'),
  ('IT-Betrieb und Wiederherstellung sichern','Sicherung und Wiederherstellung überprüfen',['Sicherungsstatus und Fehlermeldungen kontrollieren','Wiederherstellung im abgestimmten Testumfang nachweisen'],'7.1.3','Sicherungskonzept und Betriebsprotokolle','Bewerteter Wiederherstellungsnachweis und verfolgte Abweichungen')]),
 ('Energie und Umwelt im Betrieb steuern','Energie- und Umweltmanagement',[
  ('Verbräuche überwachen','Energieabweichung bewerten',['Messwerte und zugehörige Betriebsbedingungen auf Plausibilität prüfen','Auffälligkeiten bewerten und Maßnahmen mit Verantwortlichen abstimmen'],'9.1','Messwerte, Betriebsdaten und vereinbarte Bewertungsgrundlagen','Bewertete Energieentwicklung und nachvollziehbare Maßnahmen'),
  ('Ressourcen und Stoffströme steuern','Abfall- und Ressourcenmaßnahmen verfolgen',['Materialverluste und getrennte Stoffströme betrieblich erfassen','Maßnahmen umsetzen und Wirkung anhand geeigneter Daten prüfen'],'6.1','Erfasste Ressourcenverbräuche und Stoffströme','Dokumentierte Maßnahmen und bewertete Wirkung')]),
 ('Finanzen und Wirtschaftlichkeit steuern','Finanzen und Controlling',[
  ('Kosten und Ressourcen planen','Budget und Investitionsbedarf abstimmen',['Kostenstellenbedarf und geplante Investitionen aufnehmen','Wirtschaftlichkeit bewerten und Ressourcenfreigaben abstimmen'],'7.1','Unternehmensziele, Kosteninformationen und Investitionsanträge','Abgestimmter Ressourcen- und Investitionsplan'),
  ('Geschäftsverlauf auswerten','Plan-Ist-Abweichungen bewerten',['Kosten- und Leistungsdaten auf Vollständigkeit und Plausibilität prüfen','Abweichungen erläutern und vereinbarte Maßnahmen nachverfolgen'],'9.1','Freigegebener Plan und tatsächliche Geschäftsdaten','Bewerteter Geschäftsverlauf und abgestimmte Maßnahmen')]),
 ('Sichere Arbeitsbedingungen bereitstellen','Arbeitsschutz und betriebliche Führungskräfte',[
  ('Arbeitsbedingungen und Unterweisungen abstimmen','Arbeitsplatzbezogene Maßnahmen koordinieren',['Arbeitsplatzbezogene Risiken mit zuständigen Fachstellen bewerten','Festgelegte Schutzmaßnahmen und Unterweisungen nachverfolgen'],'7.1.4','Arbeitsaufgaben, betriebliche Bewertungen und freigegebene Vorgaben','Dokumentierte Schutzmaßnahmen und Unterweisungen'),
  ('Ereignisse und Beinaheereignisse bearbeiten','Sicherheitsereignis auswerten',['Ereignis melden und erforderliche Sofortmaßnahmen abstimmen','Ursachen und Verbesserungen mit den zuständigen Fachstellen verfolgen'],'10.2','Ereignismeldung und gesicherte Sachinformationen','Nachverfolgte Verbesserungsmaßnahmen und bewertete Wirksamkeit')]),
 ('Änderungen und Dokumentation lenken','Prozessverantwortliche und QMB',[
  ('Produkt- und Prozessänderungen steuern','Änderung bewerten und umsetzen',['Auswirkungen auf Qualität, Lieferfähigkeit und Schnittstellen bewerten','Freigegebene Änderung umsetzen und betroffene Unterlagen aktualisieren'],'8.5.6','Änderungsantrag und aktuelle Produkt- oder Prozessdaten','Bewertete, freigegebene und nachvollziehbar umgesetzte Änderung'),
  ('Gelenkte Informationen bereitstellen','Dokument prüfen und veröffentlichen',['Inhalt, Zuständigkeit und betroffene Zielgruppen prüfen','Dokument freigeben und aktuelle Lesefassung bereitstellen'],'7.5','Dokumentenentwurf oder anstehender Review','Aktuelle freigegebene Information mit nachvollziehbarer Historie')]),

]


def state():
    return s.query("SELECT visible,EXISTS(SELECT 1 FROM ims_processes WHERE code='DEMO-SIE-HB-CORE' AND demo) AS handbook,EXISTS(SELECT 1 FROM ims_processes WHERE code='DEMO-SIE-COMPANY' AND demo) AS company,EXISTS(SELECT 1 FROM ims_processes WHERE demo) AS installed,EXISTS(SELECT 1 FROM ims_processes WHERE demo AND parent_id IS NULL AND code IN ('DEMO-SIE-09','DEMO-SIE-10','DEMO-SIE-11','DEMO-SIE-12','DEMO-SIE-13','DEMO-SIE-14','DEMO-SIE-15','DEMO-SIE-16','DEMO-SIE-17','DEMO-SIE-18')) AS industrial FROM process_demo_settings WHERE id")[0]


@transaction.atomic
def toggle(user, visible):
    actor=require_qmb(user)
    s.query('SELECT set_process_demo_visibility(%s,%s)',[actor,visible])


@transaction.atomic
def install(user, show=True):
    actor=require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-process-demo'))")
    # Codes stay reserved. Existing drafts, inactive nodes and unrelated code collisions
    # are never overwritten or reactivated by a catalogue extension.
    existing={row['code'].strip().upper():row for row in s.query('SELECT id,code,parent_id,demo,active,live FROM ims_processes')}
    made=0
    owner=actor
    def create(parent,code,title,role,clause,inputs,outputs,description):
        nonlocal made
        if code in existing:
            node=existing[code]
            if node['demo'] and node['parent_id']==parent and node['active'] and node['live'] is not None:
                return node['id']
            return None
        references=[row['id'] for row in s.query("SELECT r.id FROM standard_references r JOIN standards s ON s.id=r.standard_id WHERE s.name LIKE '%%9001%%' AND s.edition LIKE '%%2015%%' AND r.reference=%s",[clause])]
        data=dict(title=title,owner_id=owner,description='DEMO – unverbindlicher Vorschlag für Sielaff, Herrieden. Keine bestätigte interne Verfahrensanweisung.\n'+description+'\nNormorientierung: DIN EN ISO 9001:2015, '+clause+'. Verwendete Normausgabe und Zuordnung vor Übernahme fachlich prüfen.',inputs=inputs,outputs=outputs,responsibilities='Vorgeschlagene fachliche Zuständigkeit: '+role+'. Demo-Verantwortlicher ist vorläufig der anlegende QMB; vor produktiver Nutzung ersetzen.',documents=[],references=references)
        identifier=processes.save(user,None,parent,code,data,True,True,'Optionale Industrie-Demoprozesse angelegt.')
        made+=1
        return identifier
    production=None
    for i,(root_title,role,branches) in enumerate(BRANCHES,1):
        root=create(None,f'DEMO-SIE-{i:02}',root_title,role,'4.4','Ergebnisse vorgelagerter Prozesse','Abgestimmte Ergebnisse für nachgelagerte Prozesse','Ziele, Schnittstellen, Risiken und Wirksamkeit dieses Prozessbereichs abstimmen. Die konkret benötigten Nachweise und Verantwortlichkeiten sind betrieblich festzulegen.')
        if root is None:continue
        if f'DEMO-SIE-{i:02}' not in existing:s.query('SELECT mark_demo_process(%s,%s)',[actor,root])
        for j,(main,single,work,clause,inputs,outputs) in enumerate(branches,1):
            prefix=f'DEMO-SIE-{i:02}-{j:02}'
            main_id=create(root,prefix,main,role,clause,inputs,outputs,'Ablauf planen, Zuständigkeiten festlegen und die Ergebnisse anhand vereinbarter Kriterien bewerten.')
            if main_id is None:continue
            single_id=create(main_id,prefix+'-01',single,role,clause,inputs,outputs,'Voraussetzungen und gültige Unterlagen prüfen, Tätigkeit durchführen und Abweichungen nachvollziehbar behandeln.')
            if single_id is None:continue
            for k,title in enumerate(work,1):
                child=create(single_id,prefix+f'-01-{k:02}',title,role,clause,inputs,outputs,'Arbeitsauftrag und gültige Vorgaben prüfen. Tätigkeit entsprechend der Qualifikation durchführen. Ergebnis dokumentieren; bei Abweichungen stoppen und zuständige Stelle einbeziehen. Keine realen Sicherheits- oder Prüfgrenzwerte werden durch dieses Beispiel vorgegeben.')
                if i==4 and j==2 and k==2 and child and prefix+f'-01-{k:02}' not in existing:production=child
    if production:
        today=date.today()
        risk=dict(title='DEMO: Fehlerhafte Endprüfung',owner_id=owner,description='Unvollständige Prüfschritte könnten dazu führen, dass ein nichtkonformes Gerät ausgeliefert wird.',probability=3,impact=5,action='Prüfumfang und Qualifikation abstimmen; Vollständigkeit der Prüfprotokolle stichprobenartig kontrollieren.',due_on=(today+timedelta(days=30)).isoformat(),status='open',residual_probability=None,residual_impact=None,effectiveness='')
        process_controls.save(user,production,None,'risk',risk,True,0,'Demobeispiel; Bewertung fachlich bestätigen.')
        kpi=dict(title='DEMO: Erstprüfquote',owner_id=owner,description='Ohne Nacharbeit bestandene Endprüfungen / alle Endprüfungen × 100. Zielwert ist ausschließlich ein fiktiver Demowert.',source='Fiktive Endprüfprotokolle',unit='%',direction='gte',target='98',interval_months=1,first_due=today.isoformat())
        process_controls.save(user,production,None,'kpi',kpi,True,0,'Fiktive Demo-Kennzahl ohne echte Betriebsdaten.')
    demo_diagrams.ensure(user)
    if show:toggle(user,True)
    return made
