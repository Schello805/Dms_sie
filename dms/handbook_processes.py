"""Optional handbook-based demo catalogue and editable three-band BPMN landscape.

Names and locations transcribed from the supplied photograph. Detailed activities
and handoffs below are illustrative demo content, not verified company procedures.
"""
from xml.etree import ElementTree as ET

from django.core.exceptions import ValidationError
from django.db import transaction

from . import bpmn, demo_diagrams, process_map, processes, services as s
from .policies import require_qmb

PREFIX = 'DEMO-SIE-HB-'
GROUPS = [('MANAGEMENT', 'Managementprozesse', 'management'),
          ('CORE', 'Kernprozesse', 'core'), ('SUPPORT', 'Unterstützungsprozesse', 'support')]
MANAGEMENT = [('STRATEGY', 'Strategische Planung'), ('RISK', 'Risikomanagement'),
              ('HR-STRATEGIC', 'Strategisches Personalmanagement'),
              ('FINANCE', 'Finanzmanagement'), ('IMS', 'IMS')]
CORE = [('SALES', 'Sales'), ('DEVELOPMENT', 'Entwicklung'), ('OPERATIONS', 'Betrieb'),
        ('SERVICE', 'Service'), ('CUSTOMER-SERVICE', 'Customer Service'),
        ('SERVICE-CENTER', 'Service-Center (Ilmenau)')]
SUPPORT = [('MAINTENANCE', 'Instandhaltung'), ('COMPLAINTS', 'Reklamationsmanagement'),
           ('TEST-EQUIPMENT', 'Prüfmittel'), ('IT', 'IT'), ('ACCOUNTING', 'Buchhaltung'),
           ('CUSTOMS', 'Zoll'), ('HR-OPERATIVE', 'Operatives Personalmanagement'),
           ('SUPPLIERS', 'Lieferantenmanagement'), ('IMPROVEMENT', 'Kontinuierlicher Verbesserungsprozess'),
           ('PRODUCT-MANAGEMENT', 'Produktmanagement')]
DETAILS = {
    'SALES': [('VENDING', 'Verkauf von Vending-Automaten'), ('RVM', 'Verkauf von RVM-Automaten')],
    'DEVELOPMENT': [('PRODUCT', 'Produktentwicklung'), ('SOFTWARE', 'SW-Entwicklung')],
    'OPERATIONS': [('PLANNING', 'Planung'), ('PURCHASING', 'Einkauf'),
                   ('PRODUCTION', 'Produktion (Herrieden, Oelsnitz)'), ('LOGISTICS', 'Logistik')],
    'SERVICE': [('OFFICE', 'Innendienst'), ('HOTLINE', 'Hotline'),
                ('LEVEL2', '2nd Level Support'), ('ONSITE', 'SvO')],
    'CUSTOMER-SERVICE': [('REQUEST', 'Anfrage aufnehmen'), ('REQUIREMENTS', 'Anforderungen klären'),
                         ('HANDOVER', 'Anfrage an zuständigen Kernprozess übergeben')],
    'SERVICE-CENTER': [('CALL', 'Call aufnehmen'), ('CLASSIFY', 'Serviceanliegen qualifizieren'),
                       ('HANDOVER', 'Serviceanliegen weiterleiten')],
    'OPERATIONS-PRODUCTION': [('VENDING', 'Vending-Automaten produzieren'), ('RVM', 'RVM-Automaten produzieren')],
    'OPERATIONS-PRODUCTION-VENDING': [('PARTS', 'Bauteile und Baugruppen fertigen'),
                                      ('ASSEMBLY', 'Vending-Automaten montieren'), ('INSPECTION', 'Endprüfung und Freigabe')],
    'OPERATIONS-PRODUCTION-RVM': [('PARTS', 'Bauteile und Baugruppen fertigen'),
                                  ('ASSEMBLY', 'RVM-Automaten montieren'), ('INSPECTION', 'Endprüfung und Freigabe')],
}
# Additional, deliberately shallow drilldown examples. Service is a separate core process.
SIMPLE_CORE = [('SALES', 'Sales'), ('DEVELOPMENT', 'Entwicklung'), ('FERTIGUNG', 'Fertigung'), ('SERVICE', 'Service')]
DETAILS.update({
    'FERTIGUNG': [('RVM', 'Herstellung und Montage von RVM-Automaten'), ('VENDING', 'Herstellung und Montage von Vending-Automaten')],
    'FERTIGUNG-RVM': [('PLANNING', 'RVM-Fertigung planen'), ('PARTS', 'RVM-Bauteile und Baugruppen herstellen'), ('ASSEMBLY', 'RVM-Automaten montieren'), ('INSPECTION', 'RVM-Automaten prüfen und freigeben')],
    'FERTIGUNG-VENDING': [('PLANNING', 'Vending-Fertigung planen'), ('PARTS', 'Vending-Bauteile und Baugruppen herstellen'), ('ASSEMBLY', 'Vending-Automaten montieren'), ('INSPECTION', 'Vending-Automaten prüfen und freigeben')],
    'IT': [('INFRA', 'IT-Infrastruktur betreiben und warten')],
    'IT-INFRA': [('NETWORK', 'Netzwerk betreiben'), ('SERVERS', 'Server und Dienste betreiben'), ('WORKPLACES', 'Arbeitsplätze betreuen'), ('BACKUP', 'Datensicherung und Wiederherstellung sicherstellen')],
    'IT-INFRA-NETWORK': [('MONITOR', 'Netzwerk überwachen'), ('MAINTAIN', 'Netzwerkkomponenten warten')],
    'IT-INFRA-SERVERS': [('MONITOR', 'Server überwachen'), ('PATCH', 'Updates planen und installieren')],
    'IT-INFRA-BACKUP': [('RUN', 'Datensicherung überwachen'), ('RESTORE', 'Wiederherstellung testen')],
})

DETAILS.update({
    'STRATEGY': [('CONTEXT','Unternehmensumfeld und Anforderungen bewerten'), ('GOALS','Strategische Ziele und Maßnahmen festlegen'), ('REVIEW','Zielerreichung und Strategie überprüfen')],
    'RISK': [('IDENTIFY','Risiken und Chancen identifizieren'), ('ASSESS','Risiken und Chancen bewerten'), ('ACTION','Risikomaßnahmen verfolgen und bewerten')],
    'HR-STRATEGIC': [('DEMAND','Personal- und Kompetenzbedarf planen'), ('QUALIFY','Qualifizierungsstrategie entwickeln'), ('SUCCESSION','Nachfolge und Vertretung planen')],
    'FINANCE': [('BUDGET','Budget und Liquidität planen'), ('CONTROL','Finanzergebnisse und Abweichungen bewerten'), ('REPORT','Finanzberichte bereitstellen')],
    'IMS': [('AUDIT','Interne Audits planen und durchführen'), ('REVIEW','Managementbewertung durchführen'), ('DOCUMENTS','Dokumentierte Informationen lenken')],
    'MAINTENANCE': [('PLAN','Wartungen und Inspektionen planen'), ('EXECUTE','Wartungen durchführen und dokumentieren'), ('FAULT','Störungen beheben und Betriebsmittel übergeben')],
    'COMPLAINTS': [('RECORD','Reklamationen erfassen und eingrenzen'), ('CAUSE','Ursachen analysieren und Maßnahmen umsetzen'), ('VERIFY','Wirksamkeit prüfen und Kunden informieren')],
    'TEST-EQUIPMENT': [('REGISTER','Prüfmittel erfassen und Eignung festlegen'), ('CHECK','Prüfmittel kalibrieren und überwachen'), ('RELEASE','Prüfmittel freigeben oder sperren')],
    'ACCOUNTING': [('DOCUMENTS','Belege prüfen und buchen'), ('RECONCILE','Konten und offene Posten abstimmen'), ('CLOSE','Periodenabschluss erstellen')],
    'CUSTOMS': [('CLASSIFY','Waren- und Ursprungsdaten prüfen'), ('DECLARE','Zollanmeldung und Versandunterlagen erstellen'), ('ARCHIVE','Abfertigungsnachweise prüfen und ablegen')],
    'HR-OPERATIVE': [('ONBOARD','Mitarbeitereintritt organisieren'), ('ADMIN','Personaländerungen und Qualifikationen verwalten'), ('OFFBOARD','Mitarbeiteraustritt abwickeln')],
    'SUPPLIERS': [('SELECT','Lieferanten auswählen und freigeben'), ('EVALUATE','Lieferleistung bewerten'), ('DEVELOP','Lieferantenmaßnahmen abstimmen und verfolgen')],
    'IMPROVEMENT': [('IDEAS','Verbesserungsideen aufnehmen und bewerten'), ('IMPLEMENT','Verbesserungsmaßnahmen erproben und umsetzen'), ('VERIFY','Verbesserungswirkung nachweisen')],
    'PRODUCT-MANAGEMENT': [('MARKET','Markt- und Produktfeedback auswerten'), ('PORTFOLIO','Produktportfolio und Anforderungen priorisieren'), ('LIFECYCLE','Produktänderungen und Lebenszyklus steuern')],
})

SEQUENCES = {'FERTIGUNG-RVM', 'FERTIGUNG-VENDING', 'OPERATIONS', 'CUSTOMER-SERVICE', 'SERVICE-CENTER',
             'OPERATIONS-PRODUCTION-VENDING', 'OPERATIONS-PRODUCTION-RVM'}
SITES = {'DEVELOPMENT': 'Herrieden, Ilmenau', 'DEVELOPMENT-PRODUCT': 'Herrieden, Ilmenau',
         'DEVELOPMENT-SOFTWARE': 'Herrieden, Ilmenau', 'OPERATIONS-PRODUCTION': 'Herrieden, Oelsnitz',
         'SERVICE-CENTER': 'Ilmenau'}
HANDOFFS = {
    'CUSTOMER-SERVICE': ('Kundenanfrage', 'Qualifizierte Kundenanfrage'),
    'CUSTOMER-SERVICE-REQUEST': ('Kundenanfrage', 'Erfasste Kundenanfrage'),
    'CUSTOMER-SERVICE-REQUIREMENTS': ('Erfasste Kundenanfrage', 'Abgestimmte Kundenanforderungen'),
    'CUSTOMER-SERVICE-HANDOVER': ('Abgestimmte Kundenanforderungen', 'Qualifizierte Kundenanfrage'),
    'SALES': ('Qualifizierte Kundenanfrage', 'Bestätigter Kundenauftrag'),
    'OPERATIONS': ('Bestätigter Kundenauftrag', 'Ausgelieferte Automaten mit Übergabenachweis'),
    'OPERATIONS-PLANNING': ('Bestätigter Kundenauftrag', 'Freigegebener Produktionsplan und Materialbedarf'),
    'OPERATIONS-PURCHASING': ('Freigegebener Produktionsplan und Materialbedarf', 'Geprüftes und bereitgestelltes Material'),
    'OPERATIONS-PRODUCTION': ('Geprüftes und bereitgestelltes Material', 'Geprüfte und freigegebene Automaten'),
    'OPERATIONS-LOGISTICS': ('Geprüfte und freigegebene Automaten', 'Ausgelieferte Automaten mit Übergabenachweis'),
    'SERVICE-CENTER': ('Call mit Geräte- und Fehlerdaten', 'Qualifizierter Serviceauftrag'),
    'SERVICE-CENTER-CALL': ('Call mit Geräte- und Fehlerdaten', 'Erfasster Servicefall'),
    'SERVICE-CENTER-CLASSIFY': ('Erfasster Servicefall', 'Bewertetes Serviceanliegen'),
    'SERVICE-CENTER-HANDOVER': ('Bewertetes Serviceanliegen', 'Qualifizierter Serviceauftrag'),
    'SERVICE': ('Qualifizierter Serviceauftrag', 'Dokumentierte Serviceleistung'),
}
for _kind in ('VENDING', 'RVM'):
    _prefix = 'OPERATIONS-PRODUCTION-' + _kind
    HANDOFFS[_prefix] = HANDOFFS['OPERATIONS-PRODUCTION']
    HANDOFFS[_prefix+'-PARTS'] = ('Geprüftes und bereitgestelltes Material', 'Geprüfte Bauteile und Baugruppen')
    HANDOFFS[_prefix+'-ASSEMBLY'] = ('Geprüfte Bauteile und Baugruppen', 'Montierte und konfigurierte Automaten')
    HANDOFFS[_prefix+'-INSPECTION'] = ('Montierte und konfigurierte Automaten', 'Geprüfte und freigegebene Automaten')

for _kind, _label in (('RVM','RVM-Automaten'),('VENDING','Vending-Automaten')):
    _prefix='FERTIGUNG-'+_kind
    HANDOFFS[_prefix]=('Freigegebener Fertigungsauftrag','Geprüfte und freigegebene '+_label)
    HANDOFFS[_prefix+'-PLANNING']=('Freigegebener Fertigungsauftrag','Abgestimmter Fertigungsplan')
    HANDOFFS[_prefix+'-PARTS']=('Abgestimmter Fertigungsplan','Geprüfte Bauteile und Baugruppen')
    HANDOFFS[_prefix+'-ASSEMBLY']=('Geprüfte Bauteile und Baugruppen','Montierte '+_label)
    HANDOFFS[_prefix+'-INSPECTION']=('Montierte '+_label,'Geprüfte und freigegebene '+_label)

BIOC = 'http://bpmn.io/schema/bpmn/biocolor/1.0'
ET.register_namespace('bioc', BIOC)


def installed(nodes):
    return any(node['code'] == PREFIX + 'CORE' and node.get('demo') for node in nodes)


def neutral_diagram(content):
    """Normalize legacy handbook colours without changing geometry or BPMN semantics."""
    from defusedxml.ElementTree import fromstring
    root = fromstring(content, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    if root.get('targetNamespace') != 'https://ims.local/handbook':
        return content
    for shape in root.findall('.//{' + bpmn.DI + '}BPMNShape'):
        shape.set('{' + BIOC + '}fill', '#ffffff')
        shape.set('{' + BIOC + '}stroke', '#454f54')
    return ET.tostring(root, encoding='unicode', xml_declaration=True)


def legacy_overview(nodes, include_other=True, unlinked=None):
    """Native editable BPMN layout with neutral styling and three process groups."""
    by_code = {node['code']: node for node in nodes if node['active']}
    definitions = ET.Element('{' + bpmn.BPMN + '}definitions', {
        'id': 'Definitions_Handbook', 'targetNamespace': 'https://ims.local/handbook'})
    root = demo_diagrams.child(definitions, 'bpmn:process', {'id': 'Handbook', 'isExecutable': 'false'})
    demo_diagrams.child(root, 'bpmn:documentation', text='IMS-HANDBOOK-MAP · Prozesslandkarte nach der bereitgestellten Handbuchabbildung. Gruppen sind keine zeitlichen Ablaufketten.')
    plane = demo_diagrams.child(demo_diagrams.child(definitions, 'bpmndi:BPMNDiagram', {'id': 'Diagram_Handbook'}),
                               'bpmndi:BPMNPlane', {'id': 'Plane_Handbook', 'bpmnElement': 'Handbook'})
    bounds = {}
    def shape(key, title, box, parent=root, node=None, expanded=False):
        identifier = 'HB_' + key
        element = demo_diagrams.child(parent, 'bpmn:subProcess' if expanded else 'bpmn:task',
                                      {'id': identifier, 'name': title})
        if node and node['id'] != unlinked:
            demo_diagrams.child(element, 'bpmn:documentation', text='IMS-PROCESS-ID:' + str(node['id']))
        attrs = {'id': 'Shape_' + identifier, 'bpmnElement': identifier,
                 '{' + BIOC + '}fill': '#ffffff', '{' + BIOC + '}stroke': '#454f54'}
        if expanded:
            attrs['isExpanded'] = 'true'
        visual = demo_diagrams.child(plane, 'bpmndi:BPMNShape', attrs)
        demo_diagrams.child(visual, 'dc:Bounds', dict(zip(('x', 'y', 'width', 'height'), map(str, box))))
        bounds[key] = box
        return element
    def link(key, source, target, points, label='', both=False):
        identifier = 'HB_Link_' + key
        attrs = {'id': identifier, 'sourceRef': 'HB_' + source, 'targetRef': 'HB_' + target,
                 'associationDirection': 'Both' if both else 'One'}
        demo_diagrams.child(root, 'bpmn:association', attrs)
        edge = demo_diagrams.child(plane, 'bpmndi:BPMNEdge', {'id': 'Edge_' + identifier, 'bpmnElement': identifier})
        for x, y in points:
            demo_diagrams.child(edge, 'di:waypoint', {'x': str(x), 'y': str(y)})
        if label:
            label_id = 'HB_Label_' + key
            annotation = demo_diagrams.child(root, 'bpmn:textAnnotation', {'id': label_id})
            demo_diagrams.child(annotation, 'bpmn:text', text={'Lieferung':'Liefer-\nung','Dienstleistung':'Dienst-\nleistung'}.get(label, label))
            visual = demo_diagrams.child(plane, 'bpmndi:BPMNShape', {'id': 'Shape_'+label_id, 'bpmnElement': label_id})
            x, y = points[-1]
            if source == 'CustomerInput':
                box = (77, y-37, 70, 32)
            else:
                box = (943, y-42, 76, 39)
            demo_diagrams.child(visual, 'dc:Bounds', dict(zip(('x','y','width','height'), map(str, box))))
    for key, title, _ in GROUPS:
        node = by_code.get(PREFIX + key)
        if node is None:
            continue
        box = {'MANAGEMENT': (100, 10, 900, 100), 'CORE': (100, 145, 900, 310),
               'SUPPORT': (100, 490, 900, 140)}[key]
        container = shape(key, node['data']['title'], box, node=node, expanded=True)
        if key != 'CORE':
            items = MANAGEMENT if key == 'MANAGEMENT' else SUPPORT
            for index, (suffix, _) in enumerate(items):
                item = by_code.get(PREFIX + suffix)
                if item is None:
                    continue
                x = 115 + (index % 5)*176
                y = 45 if key == 'MANAGEMENT' else 525 + (index//5)*49
                labels = {'HR-STRATEGIC':'Strategisches\nPersonalmanagement', 'COMPLAINTS':'Reklamations-\nmanagement',
                          'HR-OPERATIVE':'Operatives\nPersonalmanagement', 'SUPPLIERS':'Lieferanten-\nmanagement',
                          'IMPROVEMENT':'Kontinuierlicher\nVerbesserungsprozess'}
                title = item['data']['title']
                display_title = labels.get(suffix, title) if title == dict(MANAGEMENT + SUPPORT).get(suffix) else title
                shape(suffix, display_title, (x, y, 165, 50 if key == 'MANAGEMENT' else 44), container, node=item)
        else:
            boxes = {'SALES': (320, 180, 620, 45), 'DEVELOPMENT': (320, 235, 620, 60),
                     'OPERATIONS': (320, 305, 620, 60), 'SERVICE': (320, 375, 620, 60),
                     'CUSTOMER-SERVICE': (125, 235, 145, 66), 'SERVICE-CENTER': (125, 369, 145, 66)}
            subtitles = {'DEVELOPMENT': '\nProduktentwicklung · SW-Entwicklung\n(Herrieden, Ilmenau)',
                         'OPERATIONS': '\nPlanung · Einkauf · Produktion (Herrieden, Oelsnitz) · Logistik',
                         'SERVICE': '\nInnendienst · Hotline · 2nd Level Support · SvO'}
            for suffix, _ in CORE:
                item = by_code.get(PREFIX + suffix)
                if item is not None:
                    shape(suffix, item['data']['title'] + subtitles.get(suffix, ''), boxes[suffix], container, node=item)
    shape('CustomerInput', 'Kunde', (20, 166, 60, 270))
    shape('CustomerOutput', 'Kunde', (1020, 166, 60, 270))
    if 'CORE' in bounds:
        for key, a, b in [('Govern', 'MANAGEMENT', 'CORE'), ('Enable', 'CORE', 'SUPPORT')]:
            if a in bounds and b in bounds:
                box = bounds[a]; target = bounds[b]
                link(key, a, b, [(550, box[1]+box[3]), (550, target[1])], both=True)
    if 'SALES' in bounds:
        sales = bounds['SALES']; cy = sales[1]+sales[3]/2-8
        link('DirectSales', 'CustomerInput', 'SALES', [(80, cy), (320, cy)])
    if 'CUSTOMER-SERVICE' in bounds:
        source = bounds['CUSTOMER-SERVICE']; sy = source[1]+source[3]/2
        link('Request', 'CustomerInput', 'CUSTOMER-SERVICE', [(80, sy), (125, sy)], 'Anfrage')
        for suffix in ('SALES', 'DEVELOPMENT', 'OPERATIONS', 'SERVICE'):
            if suffix in bounds:
                box = bounds[suffix]; cy = box[1]+box[3]/2 + (8 if suffix == 'SALES' else -12 if suffix == 'SERVICE' else 0)
                link('Request_'+suffix, 'CUSTOMER-SERVICE', suffix, [(270, sy), (292, sy), (292, cy), (320, cy)])
    if 'SERVICE-CENTER' in bounds and 'SERVICE' in bounds:
        source = bounds['SERVICE-CENTER']; sy = source[1]+source[3]/2
        target = bounds['SERVICE']; ty = target[1]+target[3]/2+12
        link('Call', 'CustomerInput', 'SERVICE-CENTER', [(80, sy), (125, sy)], 'Call')
        link('ServiceCall', 'SERVICE-CENTER', 'SERVICE', [(270, sy), (305, sy), (305, ty), (320, ty)])
    for suffix, label in [('OPERATIONS', 'Lieferung'), ('SERVICE', 'Dienstleistung')]:
        if suffix in bounds:
            box = bounds[suffix]; cy = box[1]+box[3]/2
            link('Output_'+suffix, suffix, 'CustomerOutput', [(940, cy), (1020, cy)], label)
    if include_other:
        others = [node for node in nodes if not node.get('demo') and node['parent_id'] is None]
        for index, node in enumerate(others):
            column, row = divmod(index, 6)
            shape('Other_'+str(node['id']), node['data']['title'], (1120+column*240, 20+row*100, 220, 80), node=node)
    return ET.tostring(definitions, encoding='unicode', xml_declaration=True)


def overview(nodes, include_other=True, unlinked=None):
    """Three labelled bands of plain, independently editable BPMN tasks."""
    by_code = {node['code']: node for node in nodes if node['active']}
    definitions = ET.Element('{' + bpmn.BPMN + '}definitions', {'id':'Definitions_Simple', 'targetNamespace':'https://ims.local/handbook'})
    root = demo_diagrams.child(definitions, 'bpmn:process', {'id':'Handbook', 'isExecutable':'false'})
    demo_diagrams.child(root, 'bpmn:documentation', text='IMS-SIMPLE-LANDSCAPE-V1')
    plane = demo_diagrams.child(demo_diagrams.child(definitions, 'bpmndi:BPMNDiagram', {'id':'Diagram_Simple'}), 'bpmndi:BPMNPlane', {'id':'Plane_Simple', 'bpmnElement':'Handbook'})
    def box(identifier, title, x, y, width, height, node=None, parent=root, expanded=False):
        item = demo_diagrams.child(parent, 'bpmn:subProcess' if expanded else 'bpmn:task', {'id':identifier, 'name':title})
        if node and node['id'] != unlinked:
            demo_diagrams.child(item, 'bpmn:documentation', text='IMS-PROCESS-ID:'+str(node['id']))
        attrs={'id':'Shape_'+identifier, 'bpmnElement':identifier, '{'+BIOC+'}fill':'#ffffff', '{'+BIOC+'}stroke':'#454f54'}
        if expanded: attrs['isExpanded']='true'
        shape=demo_diagrams.child(plane, 'bpmndi:BPMNShape', attrs)
        demo_diagrams.child(shape, 'dc:Bounds', dict(x=str(x),y=str(y),width=str(width),height=str(height)))
        return item
    for row,(key,title,_) in enumerate(GROUPS):
        group=by_code.get(PREFIX+key)
        if not group: continue
        items={'MANAGEMENT':MANAGEMENT,'CORE':SIMPLE_CORE,'SUPPORT':SUPPORT}[key]
        visible=[by_code[PREFIX+suffix] for suffix,_ in items if PREFIX+suffix in by_code]
        y=20+row*260
        parent=box('HB_'+key,title,20,y,1100,230,group,expanded=True)
        for index,node in enumerate(visible):
            suffix=node['code'].removeprefix(PREFIX)
            box('HB_'+suffix,node['data']['title'],40+(index%5)*216,y+50+(index//5)*85,200,65,node,parent)
    if include_other:
        for index,node in enumerate(n for n in nodes if not n.get('demo') and n['parent_id'] is None):
            box('HB_Other_'+str(node['id']),node['data']['title'],1160,20+index*100,220,75,node)
    return ET.tostring(definitions,encoding='unicode',xml_declaration=True)


@transaction.atomic
def ensure(user):
    """Add a separately classified catalogue without reparenting or overwriting old data."""
    from . import company_processes
    actor = require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-company-processes'))")
    company = company_processes.ensure(user)
    rows = s.query('SELECT * FROM ims_processes')
    existing = {row['code'].upper(): row for row in rows}
    made = []
    catalogue = set()
    def add(parent, suffix, title, group):
        code = PREFIX + suffix
        item = existing.get(code)
        if item:
            if not item['demo'] or item['parent_id'] != parent or not item['active'] or item['live'] is None:
                raise ValidationError('Handbuch-Demos nicht ergänzt: '+code+' ist anderweitig belegt, deaktiviert oder unveröffentlicht. Bestehende Daten bleiben erhalten.')
            catalogue.add(item['id'])
            return item['id']
        data = dict(title=title, description='DEMO – Bezeichnung und Gliederung nach der bereitgestellten Handbuchabbildung. Detaillierte Tätigkeiten sind unverbindliche Beispiele und müssen vor produktiver Nutzung fachlich bestätigt werden.',
                    owner_id=actor, process_group=group, sites=SITES.get(suffix, ''), inputs='Abgestimmter Auftrag und gültige Vorgaben',
                    outputs='Dokumentiertes und abgestimmtes Prozessergebnis', responsibilities='Vorläufig verantwortlich: anlegender QMB.', documents=[], references=[])
        if suffix in HANDOFFS:
            data['inputs'], data['outputs'] = HANDOFFS[suffix]
        if suffix in SITES:
            data['description'] += '\nStandorte gemäß sichtbarer Beschriftung: '+SITES[suffix]+'.'
        identifier = processes.save(user, None, parent, code, data, True, True, 'Handbuch-Demostruktur ergänzt.')
        existing[code] = {'id': identifier, 'parent_id': parent, 'active': True, 'demo': True, 'live': data}
        made.append(identifier)
        catalogue.add(identifier)
        return identifier
    for key, title, group in GROUPS:
        parent = add(company, key, title, group)
        for suffix, label in {'MANAGEMENT': MANAGEMENT, 'CORE': CORE, 'SUPPORT': SUPPORT}[key]:
            add(parent, suffix, label, group)
    core=existing[PREFIX+'CORE']['id']
    add(core, 'FERTIGUNG', 'Fertigung', 'core')
    for suffix, children in DETAILS.items():
        parent = existing[PREFIX+suffix]
        data = processes.decode_payload(parent['live'])
        for key, title in children:
            add(parent['id'], suffix+'-'+key, title, data.get('process_group') or 'core')
    rows = s.query('SELECT * FROM ims_processes')
    nodes = {row['id']: {**row, 'data': processes.decode_payload(row['live'] or row['draft'])} for row in rows}
    from .demo_turtle_data import enrich
    enrich(user,nodes,catalogue,PREFIX)
    models = {row['process_id']: row for row in s.query('SELECT * FROM process_bpmn')}
    for node in nodes.values():
        if node['id'] not in catalogue or node['id'] in models or not node['active'] or not node['live']:
            continue
        children = [child for child in nodes.values() if child['parent_id'] == node['id'] and child['active'] and child['live']]
        suffix = node['code'].removeprefix(PREFIX)
        if suffix == 'CORE':
            xml = overview([node] + children, include_other=False, unlinked=node['id'])
        elif children and suffix not in SEQUENCES:
            xml = process_map.hierarchy(node, children)
        else:
            xml = demo_diagrams.build(dict(title=node['data']['title'], code=node['code']),
                                      [dict(id=child['id'], title=child['data']['title']) for child in children])
        bpmn.save(user, node['id'], xml, 0, True, 'Handbuch-Demodiagramm angelegt; Details fachlich prüfen.')
    # Refresh only byte-equivalent generated drawings. Preserve edited layouts/drafts.
    for target in dict.fromkeys([None, company, existing[PREFIX+'CORE']['id'], *[existing[PREFIX+suffix]['id'] for suffix in DETAILS]]):
        model=models.get(target)
        if not model or model['draft_xml'] != model['live_xml'] or not model['live_xml']:
            continue
        node=nodes.get(target)
        children=[child for child in nodes.values() if child['parent_id']==target and child['active'] and child['live']]
        if target not in (None,company,existing[PREFIX+'CORE']['id']):
            previous=demo_diagrams.build(dict(title=node['data']['title'],code=node['code']), [])
            suffix=node['code'].removeprefix(PREFIX)
            replacement=demo_diagrams.build(dict(title=node['data']['title'],code=node['code']),[dict(id=child['id'],title=child['data']['title']) for child in children]) if suffix in SEQUENCES else process_map.hierarchy(node,children)
            candidates=[previous]
        else:
            subset=([node]+children) if target == existing[PREFIX+'CORE']['id'] else list(nodes.values())
            unlinked=target if target == existing[PREFIX+'CORE']['id'] else None
            candidates=[legacy_overview(subset,include_other=other,unlinked=unlinked) for other in (False,True)]
            replacement=overview(subset,include_other=target is None,unlinked=unlinked)
        normalized=neutral_diagram(model['live_xml'])
        if any(normalized==neutral_diagram(candidate) for candidate in candidates):
            bpmn.save(user,target,replacement,model['edit_version'],True,'Unveränderte Demo auf einfache Prozesshierarchie aktualisiert.')
    # Replace the old company diagram only if it is exactly the generated original.
    root = nodes[company]
    by_code = {node['code']: node for node in nodes.values()}
    legacy = [by_code[code] for code in ('DEMO-SIE-REVENUE', 'DEMO-SIE-SUPPORT') if code in by_code]
    model = models.get(company)
    if model and model['draft_xml'] == model['live_xml'] == process_map.hierarchy(root, legacy):
        bpmn.save(user, company, overview(list(nodes.values()), include_other=False), model['edit_version'], True,
                  'Unveränderte Demo-Unternehmensübersicht durch Handbuch-Prozessmodell ersetzt.')
    return company, len(made)


@transaction.atomic
def open_structure(user):
    """Prepare a reviewable landscape; retain an existing public view and drawing."""
    from . import company_processes, process_demo
    require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-company-processes'))")
    rows = s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')
    model = rows[0] if rows else None
    if model is None or model['live_xml'] is None:
        previous = company_processes.overview(processes.nodes(False)) if process_demo.state()['company'] else process_map.build([node for node in processes.nodes(False) if node['parent_id'] is None])
        version = bpmn.save(user, None, previous, model['edit_version'] if model else 0, True, 'Bisherige Lesefassung vor Handbuch-Modell gesichert.')
        if model and model['draft_xml'] != previous:
            bpmn.save(user, None, model['draft_xml'], version, False, 'Vorhandenen Arbeitsstand erhalten.')
    company, count = ensure(user)
    process_demo.toggle(user, True)
    return company, count
