"""Optional connected company model, based on the user's requested business structure."""
from django.core.exceptions import ValidationError
from django.db import transaction
from . import bpmn, demo_diagrams, process_map, processes, demo_process_io, services as s
from .policies import require_qmb

COMPANY='DEMO-SIE-COMPANY'
REVENUE='DEMO-SIE-REVENUE'
BUSINESS_LINES=[('VENDING','Verkauf von Vending-Automaten'),('RVM','Verkauf von RVM-Automaten'),('SERVICE','Service')]


def overview(nodes):
    from . import handbook_processes
    if handbook_processes.installed(nodes):
        return handbook_processes.overview(nodes)
    by_code={node['code']:node for node in nodes if node['active']}
    company=by_code.get(COMPANY);revenue=by_code.get(REVENUE)
    if not company:
        return process_map.build([node for node in nodes if node['parent_id'] is None and not node['demo']])
    selected=[company];edges=[];positions={company['id']:(360,40)}
    if revenue:
        selected.append(revenue);edges.append((company['id'],revenue['id']));positions[revenue['id']]=(360,185)
        branches=[by_code['DEMO-SIE-'+key] for key,_ in BUSINESS_LINES if 'DEMO-SIE-'+key in by_code]
        for index,node in enumerate(branches):
            selected.append(node);edges.append((revenue['id'],node['id']));positions[node['id']]=(360+(index-(len(branches)-1)/2)*300,330)
    return process_map.hierarchy_diagram(selected,edges,positions)


@transaction.atomic
def ensure(user):
    """Add missing nodes and diagrams only; keep edited, inactive and published content intact."""
    actor=require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-company-processes'))")
    existing={row['code']:row for row in s.query('SELECT id,code,parent_id,demo,active,live FROM ims_processes')}
    created=[]
    def add(parent,code,title):
        if code in existing:
            item=existing[code]
            if not item['demo'] or item['parent_id']!=parent or not item['active'] or item['live'] is None:
                raise ValidationError('Unternehmensstruktur konnte nicht ergänzt werden: Kennung '+code+' ist anderweitig belegt, deaktiviert oder unveröffentlicht. Vorhandene Inhalte bleiben erhalten.')
            identifier=item['id']
        else:
            data=dict(title=title,owner_id=actor,description='DEMO – Unternehmensstruktur nach der gewünschten Gliederung. Fachlich prüfen und Zuständigkeiten festlegen, bevor dieser Beispielprozess produktiv verwendet wird.',inputs='',outputs='',responsibilities='Vorläufig verantwortlich: anlegender QMB.',documents=[],references=[])
            data.update(demo_process_io.fields(code))
            identifier=processes.save(user,None,parent,code,data,True,True,'Zusammenhängende Unternehmensstruktur ergänzt.')
            if parent is None:s.query('SELECT mark_demo_process(%s,%s)',[actor,identifier])
            existing[code]=dict(id=identifier,parent_id=parent,demo=True,active=True,live=data)
        created.append((identifier,parent,code,title))
        return identifier
    company=add(None,COMPANY,'Betrieb der Firma')
    revenue=add(company,REVENUE,'Generieren von Umsatz')
    support=add(company,'DEMO-SIE-SUPPORT','Unternehmen führen und unterstützen')
    for key,title in BUSINESS_LINES:
        code='DEMO-SIE-'+key
        branch=add(revenue,code,title)
        if key=='SERVICE':
            for suffix,label in [('REQUEST','Serviceanfrage aufnehmen'),('PLAN','Serviceeinsatz planen'),('WORK','Service durchführen'),('CLOSE','Service abrechnen und abschließen')]:add(branch,code+'-'+suffix,label)
        else:
            add(branch,code+'-ORDER','Kundenanforderungen klären und Auftrag bestätigen')
            production=add(branch,code+'-PRODUCTION','Produktion · '+('Vending-Automaten' if key=='VENDING' else 'RVM-Automaten'))
            add(production,code+'-PLANNING','Produktionsplanung')
            add(production,code+'-PURCHASING','Einkauf und Materialbereitstellung')
            manufacturing=add(production,code+'-MANUFACTURING','Fertigung und Montage')
            add(manufacturing,code+'-PARTS','Bauteile und Baugruppen fertigen')
            add(manufacturing,code+'-ASSEMBLY','Automaten montieren und konfigurieren')
            add(production,code+'-INSPECTION','Endprüfung und Produktionsfreigabe')
            add(branch,code+'-DELIVERY','Automaten ausliefern und Auftrag abrechnen')
    nodes={}
    for node in s.query('SELECT id,parent_id,code,level,active,live,draft,demo FROM ims_processes'):
        node['data'] = processes.decode_payload(node['live'] or node['draft'])
        nodes[node['id']]=node
    models={row['process_id'] for row in s.query('SELECT process_id FROM process_bpmn')}
    legacy=[node for node in nodes.values() if node['parent_id'] is None and node['id']!=company and node['active'] and node['live']]
    for identifier,parent,code,title in created:
        if identifier in models:continue
        node=nodes.get(identifier)
        # Hidden demos are not in the normal node projection; their model is filled when shown.
        if node is None:continue
        children=[nodes[item[0]] for item in created if item[1]==identifier and item[0] in nodes]
        if identifier==support:
            xml=process_map.hierarchy(node,legacy)
        elif identifier in (company,revenue):
            xml=process_map.hierarchy(node,children)
        else:
            xml=demo_process_io.diagram(dict(id=identifier,code=code,title=title),[dict(id=child['id'],title=child['data']['title']) for child in children],existing)
        bpmn.save(user,identifier,xml,0,True,'Zusammenhängendes Beispielmodell; fachlich zu prüfen.')
    return company


@transaction.atomic
def open_structure(user):
    """Freeze the existing automatic reader view and retain any unpublished drawing."""
    from . import process_demo
    require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-company-processes'))")
    rows=s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')
    model=rows[0] if rows else None
    if model is None or model['live_xml'] is None:
        public_nodes=processes.nodes(False)
        previous=overview(public_nodes) if process_demo.state()['company'] else process_map.build([node for node in public_nodes if node['parent_id'] is None],industrial=process_demo.state()['industrial'])
        version=bpmn.save(user,None,previous,model['edit_version'] if model else 0,True,'Bisherige automatische Lesefassung vor Strukturwechsel gesichert.')
        if model and model['draft_xml']!=previous:
            bpmn.save(user,None,model['draft_xml'],version,False,'Vorhandenen unveröffentlichten Zeichenstand erhalten.')
    company=ensure(user)
    process_demo.toggle(user,True)
    return company
