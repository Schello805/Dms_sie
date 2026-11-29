"""Editorial example flows for demo data, never inferred for real company processes."""
from xml.etree import ElementTree as ET
from django.db import transaction
from . import bpmn, services as s
from .policies import require_qmb

NS = {'bpmn':bpmn.BPMN,'bpmndi':bpmn.DI,'dc':'http://www.omg.org/spec/DD/20100524/DC','di':'http://www.omg.org/spec/DD/20100524/DI'}
for prefix, uri in NS.items():ET.register_namespace(prefix,uri)


# Separate triggers select alternative services, rather than requiring one after the other.
ALTERNATIVES = {
    'DEMO-SIE-12': ('Anlass der Instandhaltung?', 'Wartung', 'Störung'),
    'DEMO-SIE-14': ('Welche IT-Aufgabe?', 'Zugang', 'Sicherung'),
    'DEMO-SIE-15': ('Welches Betriebsthema?', 'Energie', 'Stoffströme'),
    'DEMO-SIE-17': ('Welcher Anlass?', 'Prävention', 'Ereignis'),
}


def child(parent, kind, attrs=None, text=None):
    prefix, name = kind.split(':')
    node = ET.SubElement(parent,'{'+NS[prefix]+'}'+name,attrs or {})
    if text is not None:node.text=text
    return node


def build(node, children):
    """Explicit demo recipe: child handoffs, or an illustrative work/check/rework loop."""
    definitions = ET.Element('{'+bpmn.BPMN+'}definitions',{'id':'Definitions_Demo','targetNamespace':'https://ims.local/demo'})
    process = child(definitions,'bpmn:process',{'id':'DemoProcess','isExecutable':'false','name':'DEMO · '+node['title']})
    child(process,'bpmn:documentation',text='Unverbindlicher Demo-Ablauf für Sielaff, Herrieden. Reihenfolge und Prüfschritte sind redaktionelle Beispiele, keine bestätigten Unternehmensabläufe. Fachlich prüfen, bevor dieser Ablauf produktiv verwendet wird.')
    plane = child(child(definitions,'bpmndi:BPMNDiagram',{'id':'Diagram_Demo'}),'bpmndi:BPMNPlane',{'id':'Plane_Demo','bpmnElement':'DemoProcess'})
    bounds = {}
    def shape(kind,identifier,title,x,y,width=180,height=90,link=None,label_bounds=None):
        item = child(process,'bpmn:'+kind,{'id':identifier,'name':title})
        if link:child(item,'bpmn:documentation',text='IMS-PROCESS-ID:'+str(link))
        attrs={'id':'Shape_'+identifier,'bpmnElement':identifier}
        if kind=='subProcess':attrs['isExpanded']='false'
        visual=child(plane,'bpmndi:BPMNShape',attrs)
        child(visual,'dc:Bounds',dict(x=str(x),y=str(y),width=str(width),height=str(height)))
        if kind=='exclusiveGateway':
            label=child(visual,'bpmndi:BPMNLabel')
            lx,ly,lw,lh=label_bounds or (x-45,y-55,140,40)
            child(label,'dc:Bounds',dict(x=str(lx),y=str(ly),width=str(lw),height=str(lh)))
        bounds[identifier]=(x,y,width,height)
    def flow(identifier,source,target,label='',points=None,label_bounds=None):
        attrs={'id':identifier,'sourceRef':source,'targetRef':target}
        if label:attrs['name']=label
        child(process,'bpmn:sequenceFlow',attrs)
        edge=child(plane,'bpmndi:BPMNEdge',{'id':'Edge_'+identifier,'bpmnElement':identifier})
        if points is None:
            x,y,w,h=bounds[source];tx,ty,tw,th=bounds[target]
            points=[(x+w,y+h/2),(tx,ty+th/2)]
        for x,y in points:child(edge,'di:waypoint',{'x':str(x),'y':str(y)})
        if label:
            # Explicit label bounds keep branch decisions readable in exported diagrams.
            label_node=child(edge,'bpmndi:BPMNLabel')
            px,py=points[0];qx,qy=points[1]
            lx,ly,lw,lh=label_bounds or ((px+qx)/2-35,(py+qy)/2-25,70,20)
            child(label_node,'dc:Bounds',dict(x=str(lx),y=str(ly),width=str(lw),height=str(lh)))
    shape('startEvent','Start','Auftrag / Bedarf',60,157,36,36)
    previous='Start'
    alternative=ALTERNATIVES.get(node.get('code'))
    if len(children)==2 and alternative:
        question,*labels=alternative
        shape('exclusiveGateway','Decision',question,160,150,50,50,label_bounds=(110,225,140,40))
        flow('Flow_Select','Start','Decision')
        for index,(item,y,label) in enumerate(zip(children,(70,290),labels),1):
            identifier='Step_'+str(index)
            shape('callActivity',identifier,item['title'],320,y,210,90,item['id'])
            points=[(210,175),(260,175),(260,115 if index==1 else 335),(320,115 if index==1 else 335)]
            flow('Flow_'+str(index),'Decision',identifier,label,points,label_bounds=(245,65 if index==1 else 350,70,40))
        shape('endEvent','End','Ergebnis übergeben',640,157,36,36)
        for index,y in enumerate((115,335),1):
            flow('Flow_End_'+str(index),'Step_'+str(index),'End',points=[(530,y),(600,y),(600,175),(640,175)])
    elif children:
        for index,item in enumerate(children):
            identifier='Step_'+str(index+1)
            shape('callActivity',identifier,item['title'],160+index*260,130,210,90,item['id'])
            flow('Flow_'+str(index+1),previous,identifier)
            previous=identifier
        end_x=160+len(children)*260
        shape('endEvent','End','Ergebnis übergeben',end_x,157,36,36)
        flow('Flow_End',previous,'End')
    else:
        shape('task','Prepare','Auftrag und freigegebene Vorgaben prüfen',160,130)
        shape('task','Work',node['title'],410,130)
        shape('exclusiveGateway','Decision','Ergebnis in Ordnung?',660,150,50,50)
        shape('task','Rework','Abweichung klären und korrigieren',410,460)
        shape('task','Record','Ergebnis dokumentieren und übergeben',800,130)
        shape('endEvent','End','Abgeschlossen',1050,157,36,36)
        flow('Flow_Prepare','Start','Prepare')
        flow('Flow_Work','Prepare','Work')
        flow('Flow_Check','Work','Decision')
        flow('Flow_Yes','Decision','Record','Ja')
        flow('Flow_End','Record','End')
        flow('Flow_No','Decision','Rework','Nein',[(685,200),(685,505),(590,505)])
        flow('Flow_Retry','Rework','Work','Erneut prüfen',[(500,460),(500,220)])
    # Rotate the editorial left-to-right recipe into a vertical flow while retaining
    # upright task rectangles and genuine diamond gateways. Endpoint docking is adjusted.
    visuals=plane.findall('{'+bpmn.DI+'}BPMNShape')
    new_bounds={}
    for visual in visuals:
        box=visual.find('{'+NS['dc']+'}Bounds');x,y,w,h=[float(box.get(k)) for k in ('x','y','width','height')]
        nx,ny=y+h/2-w/2,(x+w/2)*.75-h/2
        box.set('x',str(nx+100));box.set('y',str(ny));new_bounds[visual.get('bpmnElement')]=(nx+100,ny,w,h)
        label=visual.find('{'+bpmn.DI+'}BPMNLabel')
        if label is None and visual.get('bpmnElement') in ('Start','End'):
            label=child(visual,'bpmndi:BPMNLabel')
            child(label,'dc:Bounds',dict(x=str(nx+100+w+10),y=str(ny-2),width='110',height='40'))
        elif label is not None:
            lb=label.find('{'+NS['dc']+'}Bounds');lb.set('x',str(nx-60));lb.set('y',str(ny+5));
    flow_by_id={item.get('id'):item for item in process.findall('{'+bpmn.BPMN+'}sequenceFlow')}
    for edge in plane.findall('{'+bpmn.DI+'}BPMNEdge'):
        waypoints=edge.findall('{'+NS['di']+'}waypoint')
        for point in waypoints:
            x,y=float(point.get('x')),float(point.get('y'));point.set('x',str(y+100));point.set('y',str(x*.75))
        flow_item=flow_by_id[edge.get('bpmnElement')]
        for point,key in [(waypoints[0],'sourceRef'),(waypoints[-1],'targetRef')]:
            identifier=flow_item.get(key);ox,oy,ow,oh=bounds[identifier];nx,ny,w,h=new_bounds[identifier]
            # Map the old side point's normalized coordinates onto the new rectangle.
            oldx=float(point.get('y'))/.75;oldy=float(point.get('x'))-100
            point.set('x',str(nx+(oldy-oy)/oh*w));point.set('y',str(ny+(oldx-ox)/ow*h))
        label=edge.find('{'+bpmn.DI+'}BPMNLabel')
        if label is not None:
            lb=label.find('{'+NS['dc']+'}Bounds')
            points=[(float(point.get('x')),float(point.get('y'))) for point in waypoints]
            (px,py),(qx,qy)=max(zip(points,points[1:]),key=lambda pair:abs(pair[1][0]-pair[0][0])+abs(pair[1][1]-pair[0][1]))
            width,height=float(lb.get('width')),float(lb.get('height'))
            if abs(qy-py)>abs(qx-px):lx,ly=(px+qx)/2+10,(py+qy)/2-height/2
            else:lx,ly=(px+qx)/2-width/2,(py+qy)/2-height-4
            lb.set('x',str(lx));lb.set('y',str(ly))
    return ET.tostring(definitions,encoding='unicode',xml_declaration=True)


@transaction.atomic
def ensure(user):
    """Fill only absent models; a saved draft counts as user work and is never replaced."""
    require_qmb(user)
    s.query("SELECT pg_advisory_xact_lock(hashtext('ims-process-demo-diagrams'))")
    rows=s.query("SELECT id,parent_id,code,level,live->>'title' AS title FROM ims_processes WHERE demo AND active AND live IS NOT NULL ORDER BY code")
    by_id={row['id']:row for row in rows}
    existing={row['process_id'] for row in s.query('SELECT process_id FROM process_bpmn')}
    made=0
    for node in rows:
        # Never republish or reactivate a deliberately deactivated ancestor.
        parent=node['parent_id'];eligible=True
        while parent:
            if parent not in by_id:eligible=False;break
            parent=by_id[parent]['parent_id']
        if not eligible or node['id'] in existing:continue
        children=[row for row in rows if row['parent_id']==node['id']]
        xml=build(node,children)
        bpmn.save(user,node['id'],xml,0,True,'Fehlendes Demo-Flussdiagramm ergänzt; Ablauf ist ein unverbindliches Beispiel.')
        made+=1
    return made
