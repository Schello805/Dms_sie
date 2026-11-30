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
SEQUENCES = {'OPERATIONS', 'CUSTOMER-SERVICE', 'SERVICE-CENTER',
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

BIOC = 'http://bpmn.io/schema/bpmn/biocolor/1.0'
ET.register_namespace('bioc', BIOC)


def installed(nodes):
    return any(node['code'] == PREFIX + 'CORE' and node.get('demo') for node in nodes)


def overview(nodes, include_other=True, unlinked=None):
    """Handbook layout: governance above, green customer-facing core, support below."""
    by_code = {node['code']: node for node in nodes if node['active']}
    definitions = ET.Element('{' + bpmn.BPMN + '}definitions', {
        'id': 'Definitions_Handbook', 'targetNamespace': 'https://ims.local/handbook'})
    root = demo_diagrams.child(definitions, 'bpmn:process', {'id': 'Handbook', 'isExecutable': 'false'})
    demo_diagrams.child(root, 'bpmn:documentation', text='IMS-HANDBOOK-MAP · Prozesslandkarte nach der bereitgestellten Handbuchabbildung. Gruppen sind keine zeitlichen Ablaufketten.')
    plane = demo_diagrams.child(demo_diagrams.child(definitions, 'bpmndi:BPMNDiagram', {'id': 'Diagram_Handbook'}),
                               'bpmndi:BPMNPlane', {'id': 'Plane_Handbook', 'bpmnElement': 'Handbook'})
    bounds = {}
    def shape(key, title, box, parent=root, fill='#ffffff', node=None, expanded=False):
        identifier = 'HB_' + key
        element = demo_diagrams.child(parent, 'bpmn:subProcess' if expanded else 'bpmn:task',
                                      {'id': identifier, 'name': title})
        if node and node['id'] != unlinked:
            demo_diagrams.child(element, 'bpmn:documentation', text='IMS-PROCESS-ID:' + str(node['id']))
        attrs = {'id': 'Shape_' + identifier, 'bpmnElement': identifier,
                 '{' + BIOC + '}fill': fill, '{' + BIOC + '}stroke': '#32663b' if fill in ('#d1e9ce','#b1d76c','#8cc6a0','#e4f0d8','#75bc68') else '#63736a'}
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
            demo_diagrams.child(annotation, 'bpmn:text', text=label)
            visual = demo_diagrams.child(plane, 'bpmndi:BPMNShape', {'id': 'Shape_'+label_id, 'bpmnElement': label_id})
            x, y = points[-1]
            if source == 'CustomerInput':
                box = (82, y-34, 43, 30)
            else:
                box = (970, y-38, 50, 35)
            demo_diagrams.child(visual, 'dc:Bounds', dict(zip(('x','y','width','height'), map(str, box))))
    for key, title, _ in GROUPS:
        node = by_code.get(PREFIX + key)
        if node is None:
            continue
        box = {'MANAGEMENT': (100, 20, 900, 110), 'CORE': (100, 180, 900, 350),
               'SUPPORT': (100, 580, 900, 150)}[key]
        container = shape(key, node['data']['title'], box, fill='#d1e9ce' if key == 'CORE' else '#f5f7f4', node=node, expanded=True)
        if key != 'CORE':
            items = MANAGEMENT if key == 'MANAGEMENT' else SUPPORT
            for index, (suffix, _) in enumerate(items):
                item = by_code.get(PREFIX + suffix)
                if item is None:
                    continue
                x = 115 + (index % 5)*176
                y = 59 if key == 'MANAGEMENT' else 618 + (index//5)*48
                shape(suffix, item['data']['title'], (x, y, 165, 48 if key == 'MANAGEMENT' else 43), container, node=item)
        else:
            boxes = {'SALES': (320, 218, 650, 50), 'DEVELOPMENT': (320, 290, 650, 62),
                     'OPERATIONS': (320, 370, 650, 65), 'SERVICE': (320, 450, 650, 60),
                     'CUSTOMER-SERVICE': (125, 290, 145, 66), 'SERVICE-CENTER': (125, 435, 145, 66)}
            subtitles = {'DEVELOPMENT': '\nProduktentwicklung · SW-Entwicklung\n(Herrieden, Ilmenau)',
                         'OPERATIONS': '\nPlanung · Einkauf · Produktion (Herrieden, Oelsnitz) · Logistik',
                         'SERVICE': '\nInnendienst · Hotline · 2nd Level Support · SvO'}
            for suffix, _ in CORE:
                item = by_code.get(PREFIX + suffix)
                if item is not None:
                    shape(suffix, item['data']['title'] + subtitles.get(suffix, ''), boxes[suffix], container,
                          fill='#b1d76c' if suffix in ('SALES', 'CUSTOMER-SERVICE', 'SERVICE-CENTER') else '#8cc6a0' if suffix == 'DEVELOPMENT' else '#e4f0d8', node=item)
    shape('CustomerInput', 'Kunde', (20, 200, 60, 310), fill='#75bc68')
    shape('CustomerOutput', 'Kunde', (1020, 200, 60, 310), fill='#75bc68')
    if 'CORE' in bounds:
        for key, a, b in [('Govern', 'MANAGEMENT', 'CORE'), ('Enable', 'CORE', 'SUPPORT')]:
            if a in bounds and b in bounds:
                box = bounds[a]; target = bounds[b]
                link(key, a, b, [(550, box[1]+box[3]), (550, target[1])], both=True)
    if 'CUSTOMER-SERVICE' in bounds:
        link('Request', 'CustomerInput', 'CUSTOMER-SERVICE', [(80, 322), (125, 322)], 'Anfrage')
        for suffix in ('SALES', 'DEVELOPMENT', 'OPERATIONS'):
            if suffix in bounds:
                box = bounds[suffix]; cy = box[1]+box[3]/2
                link('Request_'+suffix, 'CUSTOMER-SERVICE', suffix, [(270, 322), (298, 322), (298, cy), (320, cy)])
    if 'SERVICE-CENTER' in bounds and 'SERVICE' in bounds:
        link('Call', 'CustomerInput', 'SERVICE-CENTER', [(80, 467), (125, 467)], 'Call')
        link('ServiceCall', 'SERVICE-CENTER', 'SERVICE', [(270, 467), (300, 467), (300, 480), (320, 480)])
    for suffix, label in [('OPERATIONS', 'Lieferung'), ('SERVICE', 'Dienstleistung')]:
        if suffix in bounds:
            box = bounds[suffix]; cy = box[1]+box[3]/2
            link('Output_'+suffix, suffix, 'CustomerOutput', [(970, cy), (1020, cy)], label)
    if include_other:
        others = [node for node in nodes if not node.get('demo') and node['parent_id'] is None]
        for index, node in enumerate(others):
            row, col = divmod(index, 4)
            shape('Other_'+str(node['id']), node['data']['title'], (100+col*235, 780+row*100, 220, 80), node=node)
    return ET.tostring(definitions, encoding='unicode', xml_declaration=True)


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
    for suffix, children in DETAILS.items():
        parent = existing[PREFIX+suffix]
        data = processes.decode_payload(parent['live'])
        for key, title in children:
            add(parent['id'], suffix+'-'+key, title, data.get('process_group') or 'core')
    rows = s.query('SELECT * FROM ims_processes')
    nodes = {row['id']: {**row, 'data': processes.decode_payload(row['live'] or row['draft'])} for row in rows}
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
