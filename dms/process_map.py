"""Diagram navigation for process hierarchies; real sequence flows remain explicitly modeled."""
from xml.etree import ElementTree as ET
from . import bpmn
from .demo_diagrams import child

# Editorial value chain, not a dependency inferred from the hierarchy or company data.
DEMO_CHAIN = (1, 2, 9, 3, 10, 4, 5, 6)
DEMO_SUPPORT = (8, 11, 12, 13, 14, 15, 16, 17, 18)


def build(nodes, industrial=None, columns=4):
    columns=6 if columns==6 else 4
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
    chain_y=155 if management else 40
    support_y=chain_y+((len(chain_slots)+columns-1)//columns)*110+5
    other_y=(support_y+((len(support_slots)+columns-1)//columns)*110+5) if support_slots else (chain_y+((len(chain_slots)+columns-1)//columns)*110+5 if chain_slots else (155 if management else 40))
    other_index=0
    for node in nodes:
        identifier='Process_'+str(node['id'])
        code=node['code'];demo=node.get('demo',False)
        demo_number=next((number for number in range(1,19) if code==f'DEMO-SIE-{number:02}'),None) if demo else None
        if demo_number in chain:
            index=chain_slots.index(demo_number);row,column=divmod(index,columns)
            x=60+(column if row%2==0 else columns-1-column)*260;y=chain_y+row*110
        elif demo_number==7:x=60;y=40
        elif demo_number in DEMO_SUPPORT:
            index=support_slots.index(demo_number);x=60+(index%columns)*260;y=support_y+(index//columns)*110
        else:
            x=60+(other_index%columns)*260;y=other_y+(other_index//columns)*110
            other_index+=1
        item=child(process,'bpmn:callActivity',{'id':identifier,'name':node['data']['title']+(' · DEMO' if demo else '')+(' · Entwurf' if not node['live'] else '')})
        child(item,'bpmn:documentation',text='IMS-PROCESS-ID:'+str(node['id']))
        shape=child(plane,'bpmndi:BPMNShape',{'id':'Shape_'+identifier,'bpmnElement':identifier})
        child(shape,'dc:Bounds',dict(x=str(x),y=str(y),width='220',height='80'))
        positions[code]=(identifier,x,y,demo)
    # Link adjacent editorial steps only when both are present. Never bridge a hidden step.
    for index,(left,right) in enumerate(zip(chain,chain[1:]),1):
        source=positions.get(f'DEMO-SIE-{left:02}');target=positions.get(f'DEMO-SIE-{right:02}')
        if source and target and source[3] and target[3]:
            identifier='DemoFlow_'+str(index)
            child(process,'bpmn:sequenceFlow',{'id':identifier,'sourceRef':source[0],'targetRef':target[0]})
            edge=child(plane,'bpmndi:BPMNEdge',{'id':'Edge_'+identifier,'bpmnElement':identifier})
            if source[2]!=target[2]:points=[(source[1]+110,source[2]+80),(target[1]+110,target[2])]
            elif target[1]>source[1]:points=[(source[1]+220,source[2]+40),(target[1],target[2]+40)]
            else:points=[(source[1],source[2]+40),(target[1]+220,target[2]+40)]
            for x,y in points:child(edge,'di:waypoint',{'x':str(x),'y':str(y)})
    return ET.tostring(definitions,encoding='unicode',xml_declaration=True)
