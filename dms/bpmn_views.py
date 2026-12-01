import json
import re
from pathlib import Path
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe
from . import bpmn, processes, process_demo, process_map, services as s, bpmn_documents, company_processes, process_turtle, process_controls, handbook_processes
from .previews import MAX_TEXT_PREVIEW_BYTES, is_previewable
from .policies import is_qmb, require_qmb

VENDOR = Path(__file__).resolve().parent/'static/vendor/bpmn/18.31.0'
ASSETS = {'modeler.js':'text/javascript','viewer.js':'text/javascript','diagram-js.css':'text/css','bpmn-js.css':'text/css','bpmn-embedded.css':'text/css'}


@require_safe
def asset(request,name):
    if name not in ASSETS:raise Http404
    return FileResponse((VENDOR/name).open('rb'),content_type=ASSETS[name])


@require_http_methods(['GET','HEAD','POST'])
def diagram(request,target=None):
    manager=is_qmb(request.user)
    if request.method=='POST':require_qmb(request.user)
    nodes=processes.nodes(manager,target)
    current=next((node for node in nodes if node['id']==target),None)
    if target is not None and current is None:raise Http404
    if request.method=='POST':
        if len(request.body)>bpmn.MAX_BYTES*6+65536:return JsonResponse({'error':'Datei ist zu groß.'},status=413)
        try:
            data=json.loads(request.body)
            if not isinstance(data,dict) or type(data.get('expected')) is not int or type(data.get('publish')) is not bool or not isinstance(data.get('reason',''),str) or len(data.get('reason',''))>4000:
                raise ValidationError('Ungültige Speicheranfrage.')
            version=bpmn.save(request.user,target,data.get('xml'),data['expected'],data['publish'],data.get('reason',''))
        except (ValueError,UnicodeDecodeError):return JsonResponse({'error':'Ungültige JSON-Anfrage.'},status=400)
        except ValidationError as error:return JsonResponse({'error':' '.join(error.messages)},status=409)
        return JsonResponse({'version':version,'message':'Diagramm veröffentlicht.' if data['publish'] else 'Arbeitsstand gespeichert.'})
    edit=bool(manager and request.GET.get('edit')=='1')
    rows=s.query('SELECT * FROM process_bpmn WHERE process_id IS NOT DISTINCT FROM %s',[target])
    model=rows[0] if rows else None
    xml=(model['draft_xml'] if edit else model['live_xml']) if model else None
    history=s.query('SELECT r.revision,r.published_at,u.display_name FROM process_bpmn_revisions r JOIN users u ON u.id=r.actor_id WHERE process_id IS NOT DISTINCT FROM %s ORDER BY revision DESC',[target]) if manager else []
    by_id={node['id']:node for node in nodes}
    choices=[{'id':node['id'],'title':node['code']+' · '+node['data']['title'],'name':node['data']['title'],'info_url':reverse('process_step_info',args=[node['id']]),'available':all(by_id[identifier]['active'] and by_id[identifier]['live'] is not None for identifier in node['path']),'level':node['label'],'group':node['process_group'],'description':node['data'].get('description','')[:1200],'url':reverse('process_detail',args=[node['id']])} for node in nodes if node['id']!=target]
    crumbs=[by_id[identifier] for identifier in current['path'] if identifier in by_id] if current else []
    search=request.GET.get('q','').strip()[:200] if not current else ''
    children=[node for node in nodes if node['parent_id']==target] if not search else [node for node in nodes if node['search_match']]
    if search:children=[node for node in processes.nodes(manager,None,search) if node['search_match']]
    demo_state=process_demo.state()
    structure=bool(edit and target is None and request.GET.get('structure')=='company' and demo_state['company'])
    handbook_structure=bool(edit and target is None and request.GET.get('structure')=='handbook' and demo_state['handbook'])
    navigation=not xml and not edit
    if handbook_structure:
        xml=handbook_processes.overview(nodes)
    elif structure or (not xml and target is None and not search and demo_state['company']):
        xml=company_processes.overview(nodes)
    elif not xml and children:
        xml=process_map.hierarchy(current,children) if current else process_map.build(children,industrial=demo_state['industrial'])
    if target is None and xml and not edit:
        xml=process_map.visible_xml(xml,{node['id'] for node in nodes})
        # A saved empty/fully filtered map must not mask enabled demo data.
        # Render the catalogue without modifying either saved revision.
        if not search and demo_state['visible'] and demo_state['installed'] and not process_map.has_shapes(xml):
            xml=company_processes.overview(nodes) if demo_state['company'] else process_map.build(children,industrial=demo_state['industrial'])
    if xml:
        xml=handbook_processes.neutral_diagram(xml)
    document_ids=None if edit else set(re.findall(r'IMS-DOCUMENT-ID:(\d+)',xml or ''))
    document_ids=[int(identifier) for identifier in document_ids if len(identifier)<=19 and 0<int(identifier)<=9223372036854775807] if document_ids is not None else None
    uid=s.actor(request.user) if request.user.is_authenticated else None
    document_choices=bpmn_documents.choices(request.user,document_ids,drafts=edit)
    linked_documents=[];references=[]
    if current:
        linked_documents=s.query('''SELECT d.number,v.title,l.kind_slug,l.number_slug FROM documents d JOIN document_versions v ON v.id=current_release(d.id) JOIN document_links l ON l.document_id=d.id WHERE d.id=ANY(%s::bigint[]) AND ((NOT d.login_required) OR can_read_version(%s,v.id)) ORDER BY d.number''',[current['data'].get('documents',[]),uid])
        references=s.query('SELECT s.name,s.edition,r.reference,r.label FROM standard_references r JOIN standards s ON s.id=r.standard_id WHERE r.id=ANY(%s::bigint[]) ORDER BY s.name,r.reference',[current['data'].get('references',[])])
    config={'canEdit':manager,'showTurtle':request.GET.get('turtle')=='1' and bool(current),'initialDirty':structure or handbook_structure,'hasDraft':bool(model and model['draft_xml']!=model['live_xml']),'xml':xml or (bpmn.EMPTY if edit else ''),'edit':edit,'expected':model['edit_version'] if model else 0,'processes':choices,'documents':document_choices,'url':reverse('process_bpmn',args=[target]) if target else request.path,'code':current['code'] if current else 'Prozesslandkarte','parent_url':reverse('process_detail',args=[current['parent_id']]) if current and current['parent_id'] else reverse('processes'),'navigation':navigation,'stateKey':str(target or 'map'),'documents_url':reverse('process_bpmn_documents',args=[target]) if edit and target else reverse('process_map_documents') if edit else None,'upload_url':reverse('create')+'?process_upload=1' if edit else None}
    turtle = process_turtle.details(request.user, target, current) if current else None
    kpis = process_controls.turtle_summary(request.user, target, current['data']) if current else None
    return render(request,'dms/bpmn.html',{'handbook_preview':handbook_structure,'kpis':kpis,'turtle':turtle,'owner':turtle['owner'] if turtle else None,'search':search,'demo_state':demo_state,'documents':linked_documents,'references':references,'crumbs':crumbs,'current':current,'manager':manager,'edit':edit,'config':config,'history':history,'has_draft':bool(model and model['draft_xml']!=model['live_xml']),'revision':model['revision'] if model else 0})


@require_safe
def document_preview(request,document):
    from django.shortcuts import redirect
    from . import portal
    version=portal.current_version(request.user,document,public=True)
    files=s.query("SELECT f.id,f.original_name,f.size_bytes FROM version_files vf JOIN file_objects f ON f.id=vf.file_id WHERE vf.version_id=%s ORDER BY CASE WHEN vf.purpose='RELEASE' THEN 0 WHEN lower(f.original_name) LIKE '%%.pdf' THEN 1 WHEN lower(f.original_name) LIKE '%%.txt' THEN 2 ELSE 3 END,f.id LIMIT 1",[version])
    if not files:raise Http404('Keine Lesefassung vorhanden.')
    if not is_previewable(files[0]):
        from django.http import HttpResponse
        return HttpResponse('Für diese Datei ist keine Vorschau verfügbar. Bitte das Dokument vollständig öffnen.',status=409,content_type='text/plain; charset=utf-8')
    return redirect(reverse('pdf_viewer',args=[version,files[0]['id']])+'?embedded=1')


@require_safe
def step_info(request,target):
    return JsonResponse(process_turtle.details(request.user,target))


@require_safe
def documents(request,target=None):
    require_qmb(request.user)
    if target is not None and not any(node['id']==target for node in processes.nodes(True,target)):
        raise Http404
    return JsonResponse({'documents':bpmn_documents.choices(request.user,drafts=True)})
