"""Editorial demo examples, deliberately separate from real company records."""
from datetime import date
from . import process_controls, processes, services as s

# role, input, output, resources, method, criterion, KPI, formula, illustrative target
PROFILES = {
 'STRATEGY': ('Geschäftsführung', 'Markt-, Kunden- und Unternehmensergebnisse', 'Abgestimmte Ziele und Maßnahmen', 'Strategieworkshop, Marktanalyse, Maßnahmenliste', 'Jährliche Strategieplanung und regelmäßige Zielverfolgung', 'Ziele haben Verantwortliche und nachvollziehbare Termine', 'Termingerechte Strategiemaßnahmen', 'Fristgerecht abgeschlossene Maßnahmen / fällige Maßnahmen × 100', '90'),
 'RISK': ('Risikoverantwortliche und Geschäftsführung', 'Veränderungen, Vorfälle und Prozessbewertungen', 'Bewertete Risiken und vereinbarte Maßnahmen', 'Risikoregister und Bewertungsmatrix', 'Risiken identifizieren, bewerten und Maßnahmen auf Wirksamkeit prüfen', 'Wesentliche Risiken sind bewertet und zugeordnet', 'Fristgerechte Risikomaßnahmen', 'Fristgerecht erledigte Risikomaßnahmen / fällige Risikomaßnahmen × 100', '95'),
 'HR-STRATEGIC': ('Personalleitung', 'Unternehmensziele und Kompetenzbedarf', 'Personal- und Qualifizierungsplanung', 'Personalplanung, Kompetenzmatrix, Budget', 'Bedarf mit Führungskräften abstimmen und Qualifizierung planen', 'Kritische Kompetenzen und Vertretungen sind berücksichtigt', 'Abdeckung kritischer Kompetenzen', 'Abgedeckte kritische Kompetenzbedarfe / kritische Kompetenzbedarfe × 100', '95'),
 'FINANCE': ('Finanzleitung', 'Budgets, Buchungsdaten und Liquiditätsbedarf', 'Finanzplanung und bewertete Abweichungen', 'ERP, Finanzberichte und Liquiditätsplanung', 'Plan-Ist-Vergleich und Maßnahmen bei Abweichungen', 'Berichte sind vollständig und termingerecht', 'Pünktliche Finanzberichte', 'Fristgerecht bereitgestellte Berichte / fällige Berichte × 100', '100'),
 'IMS': ('QMB und IMS-Beauftragte', 'Auditfeststellungen, Kennzahlen und Normanforderungen', 'Bewertetes IMS und Verbesserungsmaßnahmen', 'DMS, Auditprogramm und Maßnahmenregister', 'Interne Audits, Managementbewertung und Wirksamkeitskontrolle', 'Feststellungen und Maßnahmen sind nachvollziehbar verfolgt', 'Fristgerechte Auditmaßnahmen', 'Fristgerecht abgeschlossene Auditmaßnahmen / fällige Auditmaßnahmen × 100', '95'),
 'SALES': ('Vertrieb', 'Kundenanfrage und Einsatzanforderungen', 'Geprüfter und bestätigter Kundenauftrag', 'CRM, Produktkonfiguration und Angebotsvorlagen', 'Anforderungen und Machbarkeit prüfen, Angebot und Auftrag abstimmen', 'Auftrag entspricht dem bestätigten Kundenbedarf', 'Vollständige Auftragsübergaben', 'Vollständige Übergaben an die Fertigungsplanung / alle Auftragsübergaben × 100', '98'),
 'DEVELOPMENT': ('Entwicklungsleitung', 'Produktanforderungen und Änderungsbedarf', 'Verifizierter und freigegebener Entwicklungsstand', 'CAD, Entwicklungsumgebung und Prüfaufbau', 'Anforderungen, Reviews, Verifizierung und Freigabe dokumentieren', 'Festgelegte Anforderungen sind nachweislich geprüft', 'Abgeschlossene Entwicklungsprüfungen', 'Erfolgreich abgeschlossene geplante Prüfungen / fällige geplante Prüfungen × 100', '95'),
 'FERTIGUNG': ('Fertigungsleitung', 'Freigegebener Fertigungsauftrag und geprüfte Komponenten', 'Geprüfte und freigegebene Automaten', 'Fertigungsplan, Montageplätze und geeignete Prüfmittel', 'Nach freigegebenen Unterlagen fertigen, prüfen und Ergebnisse dokumentieren', 'Alle vorgeschriebenen Prüfungen sind bestanden und dokumentiert', 'Erstprüfquote', 'Ohne Nacharbeit bestandene Prüfungen / alle Erstprüfungen × 100', '98'),
 'OPERATIONS': ('Betriebsleitung', 'Kundenauftrag und freigegebene Produktdaten', 'Termingerecht bereitgestelltes Produkt', 'ERP, Kapazitätsplanung und Produktionsressourcen', 'Planung, Beschaffung, Fertigung und Logistik abstimmen', 'Qualität und vereinbarter Bereitstellungstermin sind eingehalten', 'Termintreue Fertigung', 'Termingerecht fertiggestellte Aufträge / abgeschlossene Fertigungsaufträge × 100', '95'),
 'SERVICE': ('Serviceleitung', 'Serviceanfrage und Geräteinformationen', 'Dokumentiert bearbeiteter Servicefall', 'Ticketsystem, Diagnosewerkzeuge und Ersatzteile', 'Anliegen qualifizieren, Diagnose durchführen und Lösung bestätigen', 'Lösung ist dokumentiert und mit dem Kunden abgestimmt', 'Servicefälle innerhalb vereinbarter Frist', 'Innerhalb vereinbarter Frist gelöste Fälle / abgeschlossene Servicefälle × 100', '90'),
 'CUSTOMER-SERVICE': ('Customer Service', 'Kundenanfrage', 'Qualifizierte und zugeordnete Anfrage', 'CRM und Anforderungscheckliste', 'Anliegen aufnehmen, klären und an zuständige Stelle übergeben', 'Anfrage ist vollständig und eindeutig zugeordnet', 'Vollständige Anfrageübergaben', 'Vollständige Übergaben / alle Anfrageübergaben × 100', '98'),
 'SERVICE-CENTER': ('Service-Center', 'Kundenmeldung und Geräteidentifikation', 'Qualifizierter Serviceauftrag', 'Ticketsystem und Diagnoseleitfaden', 'Meldung erfassen, priorisieren und Bearbeiter zuweisen', 'Priorität, Kontakt und Zuständigkeit sind hinterlegt', 'Fristgerechte Erstreaktion', 'Anfragen mit fristgerechter Erstreaktion / eingegangene Serviceanfragen × 100', '95'),
 'MAINTENANCE': ('Instandhaltung', 'Wartungsplan und Störungsmeldungen', 'Verfügbare und freigegebene Betriebsmittel', 'Wartungsplan, Werkzeuge und Ersatzteile', 'Wartungen planen, durchführen und Funktion vor Übergabe prüfen', 'Wartungsnachweis und sichere Übergabe sind dokumentiert', 'Planerfüllung Wartung', 'Fristgerecht ausgeführte Wartungen / fällige Wartungen × 100', '95'),
 'COMPLAINTS': ('Qualitätsmanagement', 'Reklamation und zugehörige Nachweise', 'Wirksame Korrekturmaßnahme und Kundenrückmeldung', 'Reklamationsregister und Ursachenanalyse', 'Fehler eingrenzen, Ursache prüfen und Wirksamkeit nachverfolgen', 'Ursache, Maßnahmen und Wirksamkeit sind dokumentiert', 'Fristgerechte Reklamationsbearbeitung', 'Fristgerecht abgeschlossene Reklamationen / fällige Reklamationen × 100', '90'),
 'TEST-EQUIPMENT': ('Prüfmittelverantwortliche', 'Prüfmittelbestand und Prüfanforderungen', 'Geeignete und freigegebene Prüfmittel', 'Prüfmittelregister, Kalibriernachweise und Kennzeichnung', 'Fristen überwachen und ungeeignete Prüfmittel sperren', 'Eignung und Status sind vor Verwendung erkennbar', 'Prüfmittel mit gültigem Status', 'Freigegebene fristgerecht geprüfte Prüfmittel / benötigte Prüfmittel × 100', '100'),
 'IT': ('IT-Leitung und IT-Betrieb', 'Betriebsanforderungen, Monitoring und Störungsmeldungen', 'Verfügbare, gewartete und abgesicherte IT-Dienste', 'Monitoring, Ticketsystem, Inventar und Administrationswerkzeuge', 'Änderungen geplant durchführen, Systeme überwachen und Wiederherstellung testen', 'Betrieb, Änderungen und Wiederherstellung sind nachvollziehbar', 'Erfolgreiche Wiederherstellungstests', 'Erfolgreiche Wiederherstellungstests / durchgeführte Wiederherstellungstests × 100', '100'),
 'ACCOUNTING': ('Buchhaltung', 'Belege und Buchungsinformationen', 'Geprüfte Buchungen und Abschlüsse', 'ERP und Belegarchiv', 'Belege prüfen, zuordnen und Abstimmungen dokumentieren', 'Buchungen sind nachvollziehbar und Abschlüsse fristgerecht', 'Fristgerechte Abschlussaufgaben', 'Fristgerecht erledigte Abschlussaufgaben / fällige Abschlussaufgaben × 100', '100'),
 'CUSTOMS': ('Zollverantwortliche', 'Versandauftrag und Wareninformationen', 'Vollständige Ausfuhr- und Zollunterlagen', 'Warenstammdaten und Zollanwendung', 'Angaben vor Versand prüfen und Abfertigungsnachweise ablegen', 'Erforderliche Unterlagen sind vor Versand vorhanden', 'Fehlerfreie Zollunterlagen', 'Ohne Korrektur akzeptierte Vorgänge / abgefertigte Vorgänge × 100', '99'),
 'HR-OPERATIVE': ('Personalbetreuung', 'Personalvorgang und freigegebener Auftrag', 'Vollständiger und nachvollziehbarer Personalvorgang', 'Personalverwaltung, Checklisten und Schulungsplanung', 'Eintritt, Änderungen und Austritt anhand freigegebener Abläufe bearbeiten', 'Erforderliche Schritte und Berechtigungen sind termingerecht erledigt', 'Vollständige Personalvorgänge', 'Vollständig fristgerecht erledigte Vorgänge / abgeschlossene Personalvorgänge × 100', '98'),
 'SUPPLIERS': ('Einkauf und Qualitätssicherung', 'Lieferleistung und Lieferanteninformationen', 'Bewertete Lieferanten und abgestimmte Maßnahmen', 'ERP, Bewertungskriterien und Lieferantenakte', 'Lieferanten auswählen, bewerten und Entwicklung verfolgen', 'Freigabestatus und Bewertung sind nachvollziehbar', 'Termingerechte Lieferungen', 'Pünktlich eingegangene Lieferungen / fällige Lieferungen × 100', '95'),
 'IMPROVEMENT': ('Prozessverantwortliche und QMB', 'Verbesserungsideen und Abweichungen', 'Umgesetzte und bewertete Verbesserungen', 'Ideenregister und Maßnahmenübersicht', 'Ideen bewerten, Maßnahmen erproben und Wirksamkeit nachweisen', 'Ergebnis und Verantwortliche sind dokumentiert', 'Wirksam abgeschlossene Verbesserungen', 'Mit bestätigter Wirksamkeit abgeschlossene Maßnahmen / bewertete Maßnahmen × 100', '90'),
 'PRODUCT-MANAGEMENT': ('Produktmanagement', 'Marktfeedback und Produktlebenszyklusdaten', 'Abgestimmte Produktanforderungen und Produktentscheidungen', 'Produktportfolio, Marktanalyse und Änderungsregister', 'Bedarf priorisieren und Entscheidungen mit Vertrieb und Entwicklung abstimmen', 'Entscheidungen haben nachvollziehbare Anforderungen und Freigaben', 'Fristgerechte Produktentscheidungen', 'Fristgerecht getroffene Entscheidungen / fällige Produktentscheidungen × 100', '90'),
}

PROFILES.update({
 'IT-INFRA-NETWORK': ('Netzwerkadministration', 'Netzanforderungen und Monitoringmeldungen', 'Verfügbares und dokumentiertes Netzwerk', 'Netzwerkmonitoring, Konfigurationssicherung und Netzplan', 'Netzkomponenten überwachen, Änderungen prüfen und Konfigurationen sichern', 'Vereinbarte Netzfunktionen sind verfügbar und Änderungen dokumentiert', 'Netzwerkverfügbarkeit', 'Verfügbare Betriebszeit / vereinbarte Betriebszeit × 100', '99.5'),
 'IT-INFRA-SERVERS': ('Systemadministration', 'Dienstanforderungen und Sicherheitsmeldungen', 'Gewartete und verfügbare Serverdienste', 'Monitoring, Inventar und Updateverwaltung', 'Dienste überwachen und freigegebene Updates im Wartungsfenster installieren', 'Diensttests nach Änderungen sind erfolgreich', 'Fristgerechte Serverupdates', 'Innerhalb vereinbarter Frist aktualisierte Systeme / fällige Systeme × 100', '95'),
 'IT-INFRA-WORKPLACES': ('IT-Support', 'Arbeitsplatzanforderung und Störungsmeldung', 'Funktionsfähiger und zugeordneter Arbeitsplatz', 'Ticketsystem, Gerätestandard und Softwareverteilung', 'Standardkonfiguration bereitstellen, Funktion prüfen und Übergabe dokumentieren', 'Ausstattung und Berechtigungen entsprechen der freigegebenen Anforderung', 'Fristgerechte Arbeitsplatzbereitstellung', 'Fristgerecht einsatzfähige Arbeitsplätze / fällige Bereitstellungen × 100', '95'),
})
for _key,_role in [('MANAGEMENT','Geschäftsführung'),('CORE','Verantwortliche der Kernprozesse'),('SUPPORT','Verantwortliche der Unterstützungsprozesse')]:
    PROFILES[_key]=(_role,'Ergebnisse und Anforderungen der zugeordneten Prozesse','Abgestimmte Ziele, Maßnahmen und Prozessbewertungen','Prozesslandkarte, Turtle und Kennzahlenübersicht','Prozesse regelmäßig bewerten und Schnittstellen abstimmen','Verantwortlichkeiten und wesentliche Schnittstellen sind dokumentiert','Aktuelle Prozessbewertungen','Fristgerecht bewertete zugeordnete Prozesse / fällige Prozessbewertungen × 100','95')


def enrich(user, nodes, catalogue, prefix):
    """Fill demo placeholders once; never rewrite user drafts or existing KPI registers."""
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-process-tree'))")
    active_owners={row['id'] for row in s.query('SELECT u.id FROM users u JOIN auth_user a ON a.id=u.auth_user_id WHERE u.active AND a.is_active')}
    existing_controls={row['process_id'] for row in s.query("SELECT DISTINCT process_id FROM process_controls WHERE kind='kpi'")}
    for node in sorted(nodes.values(),key=lambda item:item['level']):
        if node['id'] not in catalogue or not node['demo'] or not node['active'] or not node['live'] or node['draft'] != node['live']:
            continue
        # An existing register may contain definitions still awaiting publication.
        if node['id'] in existing_controls:
            continue
        current=s.query('SELECT * FROM ims_processes WHERE id=%s',[node['id']])[0]
        if current['draft'] != current['live'] or not current['active'] or not current['live']:
            continue
        data=processes.decode_payload(current['live'])
        if data.get('demo_turtle_seed') or data.get('owner_id') not in active_owners:
            continue
        # The authorized save function holds the process row lock for this transaction.
        # A concurrent KPI writer must finish before the register is checked again.
        processes.save(user,node['id'],node['parent_id'],node['code'],data,False,True,'Demo-Ergänzung vorbereiten.')
        if s.query("SELECT 1 FROM process_controls WHERE process_id=%s AND kind='kpi' LIMIT 1",[node['id']]):
            continue
        suffix=node['code'].removeprefix(prefix)
        key=next((key for key in sorted(PROFILES,key=len,reverse=True) if suffix==key or suffix.startswith(key+'-')),None)
        if key is None:
            continue
        role,inputs,outputs,resources,method,criterion,title,formula,target=PROFILES[key]
        updates={'resources':resources,'methods':method,'criteria':criterion,
                 'responsibilities':'Vorgeschlagene Rolle: '+role+'. Verantwortlicher Account: vorläufig der anlegende QMB.',
                 'inputs':inputs,'outputs':outputs}
        for field,value in updates.items():
            if not data.get(field) or data[field] in ('Vorläufig verantwortlich: anlegender QMB.','Abgestimmter Auftrag und gültige Vorgaben','Dokumentiertes und abgestimmtes Prozessergebnis'):
                data[field]=value
        data['demo_turtle_seed']=1
        if node['id'] not in existing_controls:
            kpi=dict(title='DEMO: '+title,owner_id=data['owner_id'],description=formula+'. Fiktiver Beispielzielwert; keine bestätigte Unternehmensvorgabe. Gilt für den Umfang dieses Prozesses.',source='Beispiel: '+resources,unit='%',direction='gte',target=target,interval_months=1,first_due=date.today().isoformat(),publish_in_turtle=True)
            process_controls.save(user,node['id'],None,'kpi',kpi,True,0,'Demo-Kennzahl angelegt; keine realen Messwerte.')
        processes.save(user,node['id'],node['parent_id'],node['code'],data,True,True,'Demo-Turtle und veröffentlichte Kennzahlendefinition ergänzt.')
        node['draft']=node['live']=data
        node['data']=data
