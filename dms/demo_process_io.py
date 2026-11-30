"""Illustrative, matching handoff data for the optional company demo processes."""
import json
from xml.etree import ElementTree as ET
from django.db import transaction
from . import bpmn, demo_diagrams, process_map, processes, services as s
from .policies import require_qmb


def recipe():
    result={}
    def add(code,inputs,outputs):result[code]=dict(inputs=inputs,outputs=outputs)
    add('DEMO-SIE-COMPANY','Kundenbedarf, Unternehmensziele und verfügbare Ressourcen','Erfüllte Kundenanforderungen, Umsätze und bewertete Unternehmensleistung')
    add('DEMO-SIE-REVENUE','Qualifizierte Kundenanfragen für Automaten und Service','Abgerechnete Automatenlieferungen und Serviceleistungen')
    add('DEMO-SIE-SUPPORT','Unternehmensziele, Prozessanforderungen und Rückmeldungen','Freigegebene Vorgaben sowie verfügbare und qualifizierte Ressourcen')
    for kind,device,unit in [('VENDING','Vending-Automaten','Vending-Automat'),('RVM','RVM-Automaten','RVM-Automat')]:
        prefix='DEMO-SIE-'+kind
        request='Kundenanfrage mit Anforderungen an '+device
        order='Bestätigter Fertigungsauftrag für '+device
        plan='Freigegebener Produktionsplan und Materialbedarf für '+device
        material='Geprüfte und bereitgestellte Materialien und Komponenten für '+device
        parts='Geprüfte Bauteile und Baugruppen für '+device
        assembled='Montierter und konfigurierter '+unit
        released='Geprüfter und freigegebener '+unit
        delivered='Ausgelieferter '+unit+' mit Übergabenachweis und abgerechnetem Auftrag'
        for suffix,inputs,outputs in [('',request,delivered),('-ORDER',request,order),('-PRODUCTION',order,released),('-PLANNING',order,plan),('-PURCHASING',plan,material),('-MANUFACTURING',material,assembled),('-PARTS',material,parts),('-ASSEMBLY',parts,assembled),('-INSPECTION',assembled,released),('-DELIVERY',released,delivered)]:add(prefix+suffix,inputs,outputs)
    stages=[('REQUEST','Servicemeldung mit Geräte- und Fehlerdaten','Erfasster und qualifizierter Serviceauftrag'),('PLAN','Erfasster und qualifizierter Serviceauftrag','Freigegebener Einsatzplan mit benötigten Ersatzteilen'),('WORK','Freigegebener Einsatzplan mit benötigten Ersatzteilen','Dokumentierte Serviceleistung und funktionsgeprüftes Gerät'),('CLOSE','Dokumentierte Serviceleistung und funktionsgeprüftes Gerät','Abgeschlossener Servicefall mit Leistungsnachweis und Rechnung')]
    add('DEMO-SIE-SERVICE',stages[0][1],stages[-1][2])
    for suffix,inputs,outputs in stages:add('DEMO-SIE-SERVICE-'+suffix,inputs,outputs)
    return result


RECIPES=recipe()
PRODUCTION_STEPS=('PLANNING','PURCHASING','MANUFACTURING','INSPECTION')


def fields(code):
    return dict(RECIPES.get(code,dict(inputs='',outputs='')))


def boundary_codes(code):
    if code.endswith('-PRODUCTION'):
        prefix=code.removesuffix('-PRODUCTION')
        return prefix+'-ORDER',prefix+'-DELIVERY','Fertigungsauftrag übernehmen','Zur Auslieferung'
    if code.endswith('-MANUFACTURING'):
        prefix=code.removesuffix('-MANUFACTURING')
        return prefix+'-PURCHASING',prefix+'-INSPECTION','Material übernehmen','Zur Endprüfung'
    return None


def diagram(node,children,lookup):
    xml=demo_diagrams.build(node,children)
    boundary=boundary_codes(node['code'])
    if not boundary:return xml
    source,target,start_name,end_name=boundary
    if source not in lookup or target not in lookup:return xml
    root=ET.fromstring(xml)
    for kind,code,name in [('startEvent',source,start_name),('endEvent',target,end_name)]:
        element=root.find('.//{'+bpmn.BPMN+'}'+kind)
        if element is not None:
            element.set('name',name)
            demo_diagrams.child(element,'bpmn:documentation',text='IMS-PROCESS-ID:'+str(lookup[code]['id']))
    return ET.tostring(root,encoding='unicode',xml_declaration=True)


def parent_code(code):
    if code=='DEMO-SIE-COMPANY':return None
    if code in ('DEMO-SIE-REVENUE','DEMO-SIE-SUPPORT'):return 'DEMO-SIE-COMPANY'
    if code in ('DEMO-SIE-VENDING','DEMO-SIE-RVM','DEMO-SIE-SERVICE'):return 'DEMO-SIE-REVENUE'
    if code.startswith('DEMO-SIE-SERVICE-'):return 'DEMO-SIE-SERVICE'
    for suffix in ('ORDER','PRODUCTION','DELIVERY','PLANNING','PURCHASING','MANUFACTURING','INSPECTION','PARTS','ASSEMBLY'):
        if code.endswith('-'+suffix):
            base=code.removesuffix('-'+suffix)
            return base+('-MANUFACTURING' if suffix in ('PARTS','ASSEMBLY') else '-PRODUCTION' if suffix in PRODUCTION_STEPS else '')
    return None


@transaction.atomic
def update_existing(user):
    """Fill empty released demo fields and replace only untouched generated production maps."""
    actor=require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-company-processes'))")
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-process-tree'))")
    rows=s.query('SELECT id,parent_id,code,demo,active,draft,live FROM ims_processes')
    for row in rows:
        for key in ('draft','live'):
            if isinstance(row[key],str):row[key]=json.loads(row[key])
        row['data']=row['live'] or row['draft']
    by_id={row['id']:row for row in rows};by_code={row['code']:row for row in rows}
    owners={row['id'] for row in s.query('SELECT u.id FROM users u JOIN auth_user a ON a.id=u.auth_user_id WHERE u.active AND a.is_active')}
    def eligible(row):
        expected=parent_code(row['code']);actual=by_id.get(row['parent_id'])
        if not row['demo'] or row['data'].get('owner_id') not in owners or (actual['code'] if actual else None)!=expected:return False
        node=row
        while node:
            if not node['active'] or node['live'] is None:return False
            node=by_id.get(node['parent_id'])
        return True
    updated=diagrams=preserved=0
    for code,defaults in RECIPES.items():
        row=by_code.get(code)
        if row is None:continue
        if not eligible(row) or row['draft']!=row['live']:
            preserved+=1;continue
        data=dict(row['live']);changed=False
        for key,value in defaults.items():
            if not str(data.get(key) or '').strip():data[key]=value;changed=True
        if changed:
            processes.save(user,row['id'],row['parent_id'],code,data,True,True,'Leere Demo-Inputs und -Outputs mit abgestimmten Beispielübergaben ergänzt.')
            row['data']=row['live']=row['draft']=data;updated+=1
    for kind in ('VENDING','RVM'):
        prefix='DEMO-SIE-'+kind
        for suffix,steps in [('PRODUCTION',PRODUCTION_STEPS),('MANUFACTURING',('PARTS','ASSEMBLY'))]:
            parent=by_code.get(prefix+'-'+suffix);children=[by_code.get(prefix+'-'+step) for step in steps]
            boundary=boundary_codes(prefix+'-'+suffix)
            required=[by_code.get(code) for code in boundary[:2]]
            if not parent or not eligible(parent) or parent['draft']!=parent['live'] or any(not child or child['parent_id']!=parent['id'] or not eligible(child) for child in children) or any(not node or not eligible(node) for node in required):continue
            models=s.query('SELECT * FROM process_bpmn WHERE process_id=%s',[parent['id']]);model=models[0] if models else None
            node=dict(title=parent['data']['title'],code=parent['code'])
            linked=[dict(id=child['id'],title=child['data']['title']) for child in children]
            desired=diagram(node,linked,by_code)
            if model and model['draft_xml']==model['live_xml']==desired:continue
            originals=[demo_diagrams.build(node,linked)]
            if suffix=='PRODUCTION':originals.append(process_map.hierarchy(parent,children))
            if model and not (model['draft_xml']==model['live_xml'] and model['live_xml'] in originals):preserved+=1;continue
            bpmn.save(user,parent['id'],desired,model['edit_version'] if model else 0,True,'Unveränderten Demo-Ablauf um freigegebene Input-/Output-Übergaben an Prozessgrenzen ergänzt.')
            diagrams+=1
    return dict(updated=updated,diagrams=diagrams,preserved=preserved)
