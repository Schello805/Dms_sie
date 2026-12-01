"""Diagram navigation for process hierarchies; real sequence flows remain explicitly modeled."""
from xml.etree import ElementTree as ET
from . import bpmn
from .demo_diagrams import child

# Editorial value chain, not a dependency inferred from the hierarchy or company data.
DEMO_CHAIN = (1, 2, 9, 3, 10, 4, 5, 6)
DEMO_SUPPORT = (8, 11, 12, 13, 14, 15, 16, 17, 18)


def build(nodes, industrial=None):
    if industrial is None:industrial=any(node.get('demo') and node['code'] in {f'DEMO-SIE-{number:02}' for number in range(9,19)} for node in nodes)
    chain=DEMO_CHAIN if industrial else (1,2,3,4,5,6)
    definitions=ET.Element('{'+bpmn.BPMN+'}definitions',{'id':'Definitions_Map','targetNamespace':'https://ims.local/map'})
    process=child(definitions,'bpmn:process',{'id':'Process_Map','isExecutable':'false'})
    plane=child(child(definitions,'bpmndi:BPMNDiagram',{'id':'Diagram_Map'}),'bpmndi:BPMNPlane',{'id':'Plane_Map','bpmnElement':'Process_Map'})
    positions={}
    present={node['code'] for node in nodes if node.get('demo')}
    chain_slots=[number for number in chain if f'DEMO-SIE-{number:02}' in present]
    support_slots=[number for number in DEMO_SUPPORT if f'DEMO-SIE-{number:02}' in present]
    management='DEMO-SIE-07' in present
    other_index=0
    for node in nodes:
        identifier='Process_'+str(node['id'])
        code=node['code'];demo=node.get('demo',False)
        demo_number=next((number for number in range(1,19) if code==f'DEMO-SIE-{number:02}'),None) if demo else None
        # Three vertical streams: management, value chain, supporting processes.
        if demo_number in chain:
            x=360;y=40+chain_slots.index(demo_number)*115
        elif demo_number==7:x=60;y=40
        elif demo_number in DEMO_SUPPORT:
            x=660;y=40+support_slots.index(demo_number)*115
        else:
            x=60;y=155+other_index*115
            other_index+=1
        item=child(process,'bpmn:callActivity',{'id':identifier,'name':node['data']['title']+(' · DEMO' if demo else '')+(' · Entwurf' if not node['live'] else '')})
        child(item,'bpmn:documentation',text='IMS-PROCESS-ID:'+str(node['id']))
        shape=child(plane,'bpmndi:BPMNShape',{'id':'Shape_'+identifier,'bpmnElement':identifier})
        child(shape,'dc:Bounds',dict(x=str(x),y=str(y),width='240',height='80'))
        positions[code]=(identifier,x,y,demo)
    # Link adjacent editorial steps only when both are present. Never bridge a hidden step.
    for index,(left,right) in enumerate(zip(chain,chain[1:]),1):
        source=positions.get(f'DEMO-SIE-{left:02}');target=positions.get(f'DEMO-SIE-{right:02}')
        if source and target and source[3] and target[3]:
            identifier='DemoFlow_'+str(index)
            child(process,'bpmn:sequenceFlow',{'id':identifier,'sourceRef':source[0],'targetRef':target[0]})
            edge=child(plane,'bpmndi:BPMNEdge',{'id':'Edge_'+identifier,'bpmnElement':identifier})
            points=[(source[1]+120,source[2]+80),(target[1]+120,target[2])]
            for x,y in points:child(edge,'di:waypoint',{'x':str(x),'y':str(y)})
    return ET.tostring(definitions,encoding='unicode',xml_declaration=True)


def visible_xml(content,visible_processes):
    """Project a saved landscape without hidden/deactivated linked processes or dangling edges."""
    from defusedxml.ElementTree import fromstring
    root=fromstring(content,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    removed=set()
    for element in root.iter():
        for doc in element.findall('{'+bpmn.BPMN+'}documentation'):
            text=doc.text or ''
            if text.startswith('IMS-PROCESS-ID:') and (not text[15:].isdigit() or len(text[15:])>19 or int(text[15:]) not in visible_processes):
                removed.add(element.get('id'))
    # Expanded groups own nested activities. Remove their DI elements as well.
    for element in root.iter():
        if element.get('id') in removed:
            removed.update(child.get('id') for child in element.iter() if child.get('id'))
    if root.get('targetNamespace') == 'https://ims.local/handbook' and 'HB_CORE' in removed:
        removed.update(element.get('id') for element in root.iter()
                       if element.get('id') in ('HB_CustomerInput', 'HB_CustomerOutput')
                       or (element.get('id') or '').startswith('HB_Label_'))
    for element in root.iter():
        if element.tag in ('{'+bpmn.BPMN+'}sequenceFlow','{'+bpmn.BPMN+'}association','{'+bpmn.BPMN+'}messageFlow') and (element.get('sourceRef') in removed or element.get('targetRef') in removed):removed.add(element.get('id'))
    for parent in root.iter():
        for element in list(parent):
            if element.get('id') in removed or element.get('bpmnElement') in removed or (element.tag in ('{'+bpmn.BPMN+'}incoming','{'+bpmn.BPMN+'}outgoing') and element.text in removed):parent.remove(element)
    return ET.tostring(root,encoding='unicode',xml_declaration=True)


def has_shapes(content):
    """Whether a projected diagram still contains visible BPMN shapes."""
    from defusedxml.ElementTree import fromstring
    root = fromstring(content, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    return root.find('.//{' + bpmn.DI + '}BPMNShape') is not None


def hierarchy_diagram(nodes,edges,positions,unlinked=None):
    """Explicit structural links, distinct from a temporal sequence of business activities."""
    definitions=ET.Element('{'+bpmn.BPMN+'}definitions',{'id':'Definitions_Hierarchy','targetNamespace':'https://ims.local/hierarchy'})
    process=child(definitions,'bpmn:process',{'id':'Hierarchy','isExecutable':'false'})
    child(process,'bpmn:documentation',text='Prozesszuordnung und Drilldown. Die Verbindung zeigt eine Gliederung, keine zeitliche Ablaufreihenfolge.')
    plane=child(child(definitions,'bpmndi:BPMNDiagram',{'id':'Diagram_Hierarchy'}),'bpmndi:BPMNPlane',{'id':'Plane_Hierarchy','bpmnElement':'Hierarchy'})
    for node in nodes:
        identifier='Process_'+str(node['id']);x,y=positions[node['id']]
        item=child(process,'bpmn:callActivity',{'id':identifier,'name':node['data']['title']})
        if node['id']!=unlinked:child(item,'bpmn:documentation',text='IMS-PROCESS-ID:'+str(node['id']))
        shape=child(plane,'bpmndi:BPMNShape',{'id':'Shape_'+identifier,'bpmnElement':identifier})
        child(shape,'dc:Bounds',dict(x=str(x),y=str(y),width='240',height='80'))
    for source,target in edges:
        identifier=f'Hierarchy_{source}_{target}'
        child(process,'bpmn:association',{'id':identifier,'sourceRef':'Process_'+str(source),'targetRef':'Process_'+str(target),'associationDirection':'One'})
        edge=child(plane,'bpmndi:BPMNEdge',{'id':'Edge_'+identifier,'bpmnElement':identifier})
        sx,sy=positions[source];tx,ty=positions[target]
        # Route multi-row child groups around the outside instead of through neighbours.
        if ty-sy>260:
            points=[(sx+120,sy+80),(sx+120,sy+105),(25,sy+105),(25,ty-25),(tx+120,ty-25),(tx+120,ty)]
        else:
            middle=(sy+80+ty)/2
            points=[(sx+120,sy+80),(sx+120,middle),(tx+120,middle),(tx+120,ty)]
        for x,y in points:child(edge,'di:waypoint',{'x':str(x),'y':str(y)})
    return ET.tostring(definitions,encoding='unicode',xml_declaration=True)


def hierarchy(parent,children):
    positions={parent['id']:(360,40)}
    for index,node in enumerate(children):
        row,column=divmod(index,3);count=min(3,len(children)-row*3)
        positions[node['id']]=(360+(column-(count-1)/2)*300,185+row*130)
    return hierarchy_diagram([parent]+children,[(parent['id'],node['id']) for node in children],positions,unlinked=parent['id'])
