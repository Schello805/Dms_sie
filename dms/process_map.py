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
    demo_present=any(node.get('demo') for node in nodes)
    other_index=0
    for node in nodes:
        identifier='Process_'+str(node['id'])
        code=node['code'];demo=node.get('demo',False)
        demo_number=next((number for number in range(1,19) if code==f'DEMO-SIE-{number:02}'),None) if demo else None
        if demo_number in chain:
            index=chain.index(demo_number);row,column=divmod(index,4)
            x=60+(column if row==0 else 3-column)*280;y=240+row*180
        elif demo_number==7:x=60;y=60
        elif demo_number in DEMO_SUPPORT:
            index=DEMO_SUPPORT.index(demo_number);x=60+(index%4)*280;y=660+(index//4)*160
        else:
            x=60+(other_index%3)*280;y=(1180 if demo_present else 60)+(other_index//3)*160
            other_index+=1
        item=child(process,'bpmn:callActivity',{'id':identifier,'name':node['data']['title']+(' · DEMO' if demo else '')+(' · Entwurf' if not node['live'] else '')})
        child(item,'bpmn:documentation',text='IMS-PROCESS-ID:'+str(node['id']))
        shape=child(plane,'bpmndi:BPMNShape',{'id':'Shape_'+identifier,'bpmnElement':identifier})
        child(shape,'dc:Bounds',dict(x=str(x),y=str(y),width='220',height='100'))
        positions[code]=(identifier,x,y,demo)
    # Link adjacent editorial steps only when both are present. Never bridge a hidden step.
    for index,(left,right) in enumerate(zip(chain,chain[1:]),1):
        source=positions.get(f'DEMO-SIE-{left:02}');target=positions.get(f'DEMO-SIE-{right:02}')
        if source and target and source[3] and target[3]:
            identifier='DemoFlow_'+str(index)
            child(process,'bpmn:sequenceFlow',{'id':identifier,'sourceRef':source[0],'targetRef':target[0]})
            edge=child(plane,'bpmndi:BPMNEdge',{'id':'Edge_'+identifier,'bpmnElement':identifier})
            if source[2]!=target[2]:points=[(source[1]+110,source[2]+100),(target[1]+110,target[2])]
            elif target[1]>source[1]:points=[(source[1]+220,source[2]+50),(target[1],target[2]+50)]
            else:points=[(source[1],source[2]+50),(target[1]+220,target[2]+50)]
            for x,y in points:child(edge,'di:waypoint',{'x':str(x),'y':str(y)})
    return ET.tostring(definitions,encoding='unicode',xml_declaration=True)
