"""Real browser regression tests, executed exclusively on isolated GitHub CI runners."""
import os,re,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
if os.environ.get('CI')!='true':raise SystemExit('Run this suite on CI, not against a user workstation.')
base='http://127.0.0.1:8000'
password=os.environ['DMS_DEMO_PASSWORD']
artifacts=Path('test-results');artifacts.mkdir(exist_ok=True)

def login(page,username):
 page.goto(base+'/login/')
 page.locator('input[name=username]').fill(username)
 page.locator('input[name=password]').fill(password)
 page.get_by_role('button',name='Anmelden',exact=True).click()
 expect(page.locator('.account-name')).to_be_visible()

def application_scale(page):
 return page.evaluate("""() => Object.fromEntries(['body','header','.site-logo','.main-nav>a','h1','.site-footer'].map(selector=>{
  const node=document.querySelector(selector),style=getComputedStyle(node),box=node.getBoundingClientRect();
  return [selector,{font:style.fontSize,...(selector==='header'||selector==='.site-logo'?{height:box.height}:{})}];
 }))""")

def assert_workspace(page):
 expect(page.locator('body')).to_have_class(re.compile('flow-page'))
 dimensions=page.evaluate('({height:document.scrollingElement.scrollHeight,width:document.scrollingElement.scrollWidth,h:innerHeight,w:innerWidth})')
 assert dimensions['height']<=dimensions['h']+2,f'Process page scrolls vertically: {dimensions}'
 assert dimensions['width']<=dimensions['w']+1,f'Process page overflows horizontally: {dimensions}'
 canvas=page.locator('#bpmn-canvas').bounding_box()
 assert canvas and canvas['height']>=130,f'Diagram workspace too small: {canvas}'
 footer=page.locator('.site-footer').bounding_box()
 assert footer['y']+footer['height']<=dimensions['h']+2,'Footer is outside viewport'

def assert_fitted(page):
 page.wait_for_function("""() => {
  const canvas=document.querySelector('#bpmn-canvas').getBoundingClientRect();
  const boxes=[...document.querySelectorAll('.djs-shape')].map(node=>node.getBoundingClientRect()).filter(box=>box.width&&box.height);
  if(!boxes.length)return false;
  const left=Math.min(...boxes.map(box=>box.left)),right=Math.max(...boxes.map(box=>box.right)),top=Math.min(...boxes.map(box=>box.top)),bottom=Math.max(...boxes.map(box=>box.bottom));
  return left>=canvas.left+8&&right<=canvas.right-8&&top>=canvas.top+8&&bottom<=canvas.bottom-8&&
   (right-left>=canvas.width*.7||bottom-top>=canvas.height*.7);
 }""",timeout=10000)

def drag_touch(page,box,engine='chromium',dx=45,dy=35):
 x,y=box['x']+box['width']/2,box['y']+box['height']/2
 if engine=='chromium':
  session=page.context.new_cdp_session(page)
  try:
   session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
   for step in range(1,13):session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx*step/12,'y':y+dy*step/12}]})
   session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  finally:session.detach()
 else:
  page.evaluate("""async ({x,y,dx,dy})=>{
   const target=document.elementFromPoint(x,y);
   const send=(type,px,py)=>{const point={identifier:17,target,clientX:px,clientY:py,pageX:px+scrollX,pageY:py+scrollY};const event=document.createEvent('TouchEvent');event.initEvent(type,true,true);Object.defineProperties(event,{touches:{value:type==='touchend'?[]:[point]},targetTouches:{value:type==='touchend'?[]:[point]},changedTouches:{value:[point]}});target.dispatchEvent(event);};
   send('touchstart',x,y);
   for(let step=1;step<=12;step++){send('touchmove',x+dx*step/12,y+dy*step/12);await new Promise(requestAnimationFrame);}
   send('touchend',x+dx,y+dy);
  }""",{'x':x,'y':y,'dx':dx,'dy':dy})


def verify_box_drag(page,touch=False,engine='chromium'):
 page.bring_to_front()
 expect(page.locator('#flow-select')).to_be_enabled()
 page.locator('#flow-select').click()
 expect(page.locator('#flow-select')).to_have_attribute('aria-pressed','true')
 # Keep the isolated-box check away from auto-scroll edges and inside its group.
 handbook=bool(page.locator('[data-element-id=HB_FINANCE]').count())
 # Each input engine moves its own tile, avoiding drops onto a tile moved by a previous engine.
 tile='HB_RISK' if touch and engine=='webkit' else 'HB_STRATEGY' if touch else 'HB_FINANCE'
 shape=page.locator('[data-element-id='+tile+'] .djs-hit-all') if handbook else page.locator('.djs-shape .djs-hit-all').first
 dx,dy=(20,0) if handbook else (45,35)
 shape_id=shape.evaluate("el=>el.closest('.djs-element').dataset.elementId")
 bounds="""()=>{const root=new DOMParser().parseFromString(JSON.parse(document.querySelector('#bpmn-config').textContent).xml,'text/xml');return Object.fromEntries([...root.getElementsByTagNameNS('*','BPMNShape')].map(shape=>{const bounds=shape.getElementsByTagNameNS('*','Bounds')[0];return [shape.getAttribute('bpmnElement'),['x','y'].map(key=>Number(bounds.getAttribute(key)))];}));}"""
 original=page.evaluate(bounds)
 camera=page.locator('#bpmn-canvas .viewport').get_attribute('transform')
 box=shape.bounding_box()
 if not touch:
  page.evaluate("""({x,y})=>{window.imsDragDebug={hit:document.elementFromPoint(x,y)?.closest('.djs-element')?.dataset.elementId,visible:document.visibilityState,events:[]};for(const type of ['mousedown','mouseup'])window.addEventListener(type,event=>window.imsDragDebug.events.push({type,x:event.clientX,y:event.clientY,id:event.target.closest?.('.djs-element')?.dataset.elementId}),{capture:true,once:true});}""",{'x':box['x']+box['width']/2,'y':box['y']+box['height']/2})
 if touch:drag_touch(page,box,engine,dx,dy)
 else:
  page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
  page.mouse.down();page.mouse.move(box['x']+box['width']/2+dx,box['y']+box['height']/2+dy,steps=12);page.mouse.up()
 try:expect(page.locator('#bpmn-status')).to_have_text('Ungespeicherte Änderungen.')
 except Exception:
  if not touch:print('Mouse drag diagnostics:',json.dumps(page.evaluate('window.imsDragDebug')),flush=True)
  page.screenshot(path=str(artifacts/('drag-debug-'+engine+'-'+str(touch)+'.png')))
  raise
 assert page.locator('#bpmn-canvas .viewport').get_attribute('transform')==camera,'Dragging a box moved the entire viewport'
 page.get_by_role('button',name='Arbeitsstand speichern',exact=True).click()
 expect(page.locator('#bpmn-status')).to_have_text('Arbeitsstand gespeichert.')
 page.reload();expect(page.locator('#flow-select')).to_be_enabled()
 saved=page.evaluate(bounds)
 assert saved[shape_id]!=original[shape_id],'Box position was not saved'
 for identifier in original:
  if identifier!=shape_id:assert saved[identifier]==original[identifier],'Neighbour moved with dragged box: '+identifier
 page.locator('#flow-pan').click()
 expect(page.locator('#flow-pan')).to_have_attribute('aria-pressed','true')
 camera=page.locator('#bpmn-canvas .viewport').get_attribute('transform')
 box=page.locator('.djs-shape .djs-hit-all').first.bounding_box()
 if touch:drag_touch(page,box,engine)
 else:
  page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
  page.mouse.down();page.mouse.move(box['x']+box['width']/2+45,box['y']+box['height']/2+35,steps=12);page.mouse.up()
 assert page.locator('#bpmn-canvas .viewport').get_attribute('transform')!=camera,'Explicit pan mode did not move the view'
 expect(page.locator('#bpmn-status')).not_to_have_text('Ungespeicherte Änderungen.')
 page.locator('#flow-select').click()
 expect(page.locator('#flow-select')).to_have_attribute('aria-pressed','true')
 # diagram-js suppresses canvas clicks for 400 ms after dragging.
 page.wait_for_timeout(450)


def open_tools(page):
 if page.locator('.flow-edit-menu').get_attribute('open') is None:page.locator('.flow-edit-menu>summary').click()

def place_shape(page,shape,drag=False):
 button=page.locator('[data-flow-shape="'+shape+'"]')
 if drag:
  source=button.bounding_box();target=page.locator('#bpmn-canvas').bounding_box()
  page.mouse.move(source['x']+source['width']/2,source['y']+source['height']/2)
  page.mouse.down()
  page.mouse.move(target['x']+450,target['y']+200,steps=20)
  page.mouse.up()
 else:
  button.click()
  page.locator('#bpmn-canvas').click(position={'x':450,'y':200})
 # diagram-js 18.31.0 guards canvas clicks for 400 ms after placing an element.
 page.wait_for_timeout(450)

def assert_aligned(page,selectors):
 # A sidebar can appear before the shared stylesheet has finished loading.
 # Measure all boxes in one frame, rather than mixing pre- and post-style geometry.
 page.wait_for_load_state('load')
 page.wait_for_function('''selectors => {
  const boxes=selectors.map(selector=>document.querySelector(selector)?.getBoundingClientRect());
  return boxes.every(box=>box&&box.width>0&&box.height>0) &&
   Math.max(...boxes.map(box=>box.y))-Math.min(...boxes.map(box=>box.y))<=1 &&
   Math.max(...boxes.map(box=>box.height))-Math.min(...boxes.map(box=>box.height))<=1;
 }''',arg=selectors,timeout=5000)
 boxes=page.evaluate('selectors=>selectors.map(selector=>{const b=document.querySelector(selector)?.getBoundingClientRect();return b?{y:b.y,height:b.height}:null})',selectors)
 assert all(boxes),f'Missing visible controls: {selectors}'
 assert max(b['y'] for b in boxes)-min(b['y'] for b in boxes)<=1,f'Controls are vertically offset: {boxes}'
 assert max(b['height'] for b in boxes)-min(b['height'] for b in boxes)<=1,f'Control heights differ: {boxes}'

def upload(page,number,qmb=False):
 page.goto(base+'/new/')
 expect(page.locator('label[for=id_document_type] .required-marker')).to_have_count(1)
 page.locator('[name=document_type]').select_option(label='Arbeitsanweisungen')
 expect(page.locator('[name=number]')).to_have_value(re.compile(r'AA-\d+'))
 expect(page.locator('[name=number]')).to_have_attribute('required','')
 page.locator('[name=number]').fill(number)
 expect(page.locator('[name=effective_from]')).to_have_attribute('type','date')
 assert_aligned(page,['#id_document_type','#id_number'])
 assert_aligned(page,['#id_department','#id_classification'])
 # A wrapped label must not push just one of the paired controls down.
 label=page.locator('label[for=id_document_type]')
 original=label.inner_html()
 label.evaluate('(node)=>node.firstChild.textContent="Dokumentenart mit einer ausführlichen mehrzeiligen Beschriftung für die Zuordnung im Managementsystem "')
 assert_aligned(page,['#id_document_type','#id_number'])
 label.evaluate('(node,html)=>node.innerHTML=html',original)
 page.locator('[name=title]').fill(number+' Dokument')
 page.locator('[name=department]').select_option(label='Informationstechnik')
 page.locator('[name=file]').set_input_files({'name':'ci.txt','mimeType':'text/plain','buffer':b'Synthetic browser fixture'})
 page.get_by_role('button',name='Hochladen und direkt freigeben' if qmb else 'Zur QMB-Freigabe senden',exact=True).click()
 expect(page).to_have_url(re.compile(r'/versions/\d+/$'))
 return page.url

with sync_playwright() as p:
 browser=p.chromium.launch()
 for device,options in [('desktop',{'viewport':{'width':1440,'height':1000}}),('tablet',{'viewport':{'width':820,'height':1180},'is_mobile':True,'has_touch':True})]:
  contexts=[]
  try:
   pages={}
   for username in ('autor','pruefer','leser'):
    context=browser.new_context(**options);context.tracing.start(screenshots=True,snapshots=True,sources=True);contexts.append(context)
    page=context.new_page();login(page,username);pages[username]=page
   author,qmb,reader=(pages[name] for name in ('autor','pruefer','leser'))
   reader.goto(base+'/')
   catalog_scale=application_scale(reader)
   parent=None
   titles=[]
   for level in range(1,5):
    qmb.goto(base+'/processes/new/'+('?parent='+parent if parent else ''))
    title=f'CI Prozess {device} Ebene {level}';titles.append(title)
    qmb.locator('[name=code]').fill(f'CI-P-{device}-{level}')
    qmb.locator('[name=title]').fill(title)
    qmb.locator('[name=description]').fill('Prozessbeschreibung für den Drilldown')
    if not qmb.locator('[name=inputs]').is_visible():qmb.get_by_text('Prozess-Turtle: Input, Output und Durchführung',exact=True).click()
    for field,value in [('inputs','CI Input '+device+' Ebene '+str(level)),('outputs','CI Output '+device+' Ebene '+str(level)),('resources','CI Montageplatz'),('methods','CI Arbeitsanweisung'),('criteria','CI Abnahmekriterien')]:qmb.locator('[name='+field+']').fill(value)
    qmb.get_by_role('button',name='Veröffentlichen',exact=True).click()
    expect(qmb.get_by_role('heading',name=title,exact=True)).to_be_visible()
    parent=qmb.url.rstrip('/').split('/')[-1]
   reader.goto(base+'/processes/')
   assert_workspace(reader)
   assert application_scale(reader)==catalog_scale,'Application chrome changes scale between documents and processes'
   reader.screenshot(path=str(artifacts/(device+'-process-landscape.png')),full_page=True)
   for title in titles:
    expect(reader.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
    if not reader.get_by_role('button',name=re.compile(re.escape(title))).count():
     reader.locator('#flow-find').fill(title)
     reader.locator('#flow-find-results').get_by_role('link',name=re.compile(re.escape(title))).click()
     expect(reader.get_by_role('heading',name=title,exact=True)).to_be_visible()
     continue
    reader.get_by_role('button',name=re.compile(re.escape(title))).click()
    reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
    expect(reader.get_by_role('heading',name=title,exact=True)).to_be_visible()
   expect(reader.locator('.process-breadcrumb [aria-current=page]')).to_have_text(titles[-1])
   assert reader.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Process drilldown overflows viewport'
   reader.screenshot(path=str(artifacts/(device+'-process-drilldown.png')),full_page=True)
   expect(reader.locator('#flow-handoff-input .flow-handoff-value')).to_contain_text('CI Input '+device+' Ebene 4')
   expect(reader.locator('#flow-handoff-output .flow-handoff-value')).to_contain_text('CI Output '+device+' Ebene 4')
   parent_link=reader.locator('#flow-handoff-input').get_by_role('link',name='↑ '+titles[-2],exact=True)
   expect(parent_link).to_be_visible()
   parent_link.click()
   expect(reader.get_by_role('heading',name=titles[-2],exact=True)).to_be_visible()
   reader.go_back()
   expect(reader.get_by_role('heading',name=titles[-1],exact=True)).to_be_visible()
   left=reader.locator('#flow-handoff-input').bounding_box();middle=reader.locator('#bpmn-canvas').bounding_box();right=reader.locator('#flow-handoff-output').bounding_box()
   assert left['x']+left['width']<=middle['x']+1 and right['x']>=middle['x']+middle['width']-1,'Input/output are not beside the diagram'
   reader.locator('#flow-handoffs-toggle').click()
   expect(reader.locator('#flow-handoff-input')).to_be_hidden()
   reader.locator('#flow-handoffs-toggle').click()
   expect(reader.locator('#flow-handoff-input')).to_be_visible()
   reader.goto(base+f'/processes/{parent}/?turtle=1')
   expect(reader.locator('#flow-info')).to_be_visible()
   turtle_box=reader.locator('#flow-info').bounding_box()
   viewport=reader.viewport_size
   assert turtle_box['width']>=viewport['width']*.94 and turtle_box['height']>=viewport['height']*.92,'Turtle does not use the available screen'
   assert turtle_box['x']>=0 and turtle_box['y']>=0,'Turtle extends beyond the viewport'
   assert reader.locator('.process-turtle').evaluate("node=>getComputedStyle(node,'::before').opacity==='0.2'"),'Turtle background opacity differs from 20%'
   assert reader.locator('.process-turtle').evaluate("node=>getComputedStyle(node,'::before').backgroundImage.includes('turtle-sketch-left.webp')"),'Turtle illustration missing'
   legs=[reader.locator(selector).bounding_box() for selector in ('.turtle-people','.turtle-resources','.turtle-methods','.turtle-criteria')]
   assert max(box['width'] for box in legs)-min(box['width'] for box in legs)<=1,'Turtle leg panels differ in width'
   assert max(box['height'] for box in legs)-min(box['height'] for box in legs)<=1,'Turtle leg panels differ in height'
   assert abs(legs[0]['y']-legs[1]['y'])<=1 and abs(legs[2]['y']-legs[3]['y'])<=1,'Turtle leg panels are staggered'
   body=reader.locator('.turtle-center').bounding_box();head=reader.locator('.turtle-input').bounding_box();tail=reader.locator('.turtle-output').bounding_box()
   assert head['x']<body['x']<tail['x'],'Turtle head/input and tail/output do not face left/right'

   expect(reader.locator('.turtle-input')).to_contain_text('CI Input '+device+' Ebene 4')
   reader.locator('#flow-info-close').click()
   qmb.goto(base+f'/processes/{parent}/?turtle=1')
   qmb.get_by_role('link',name='Womit? bearbeiten',exact=True).click()
   expect(qmb.get_by_role('heading',name='Womit? bearbeiten',exact=True)).to_be_visible()
   qmb.locator('[name=resources]').fill('CI Montageplatz')
   qmb.get_by_role('button',name='Veröffentlichen',exact=True).click()
   qmb.get_by_role('link',name='+ Kennzahl',exact=True).click()
   qmb.locator('[name=title]').fill('CI Termintreue '+device)
   qmb.locator('[name=description]').fill('Pünktliche Lieferungen / alle Lieferungen × 100')
   qmb.locator('[name=owner_id]').select_option(index=0)
   qmb.locator('[name=source]').fill('CI ERP')
   qmb.locator('[name=unit]').fill('%')
   qmb.locator('[name=target]').fill('95')
   qmb.get_by_role('button',name='Speichern',exact=True).click()
   qmb.goto(base+f'/processes/{parent}/?turtle=1')
   expect(qmb.locator('.turtle-kpi')).to_contain_text('Noch kein Messwert')
   qmb.get_by_role('link',name='Messwert erfassen / Verlauf →',exact=True).click()
   qmb.locator('[name=value]').fill('96')
   qmb.get_by_role('button',name='Messwert speichern',exact=True).click()
   qmb.goto(base+f'/processes/{parent}/?turtle=1')
   expect(qmb.locator('.turtle-kpi')).to_contain_text('Ziel erreicht')
   expect(qmb.locator('.turtle-kpi')).to_contain_text('Definition noch nicht im Prozess veröffentlicht')
   qmb.screenshot(path=str(artifacts/(device+'-turtle-kpis.png')))
   reader.goto(base+f'/processes/{parent}/?turtle=1')
   expect(reader.locator('.turtle-kpi')).to_have_count(0)
   reader.locator('#flow-info-close').click()
   qmb.goto(base+f'/processes/{parent}/bpmn/?edit=1')
   expect(qmb.locator('#bpmn-status')).to_have_text('Editor bereit. Änderungen werden nicht automatisch gespeichert.')
   qmb.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').click()
   expect(qmb.locator('.djs-context-pad.open')).not_to_be_visible()
   expect(qmb.locator('#flow-delete')).to_be_enabled()
   qmb.locator('#bpmn-name').fill('CI BPMN Start '+device)
   qmb.locator('#bpmn-name').press('Tab')
   qmb.get_by_role('button',name='Prozess auswählen',exact=True).click()
   qmb.locator('#flow-link-query').fill('nicht-vorhanden-987654')
   expect(qmb.locator('#flow-link-results')).to_have_text('Keine passenden Einträge gefunden.')
   qmb.locator('#flow-link-query').fill('')
   linked_process=qmb.locator('.flow-link-option strong').first.inner_text()
   qmb.locator('.flow-link-option').first.click()
   expect(qmb.locator('#flow-process-current')).to_have_text(linked_process)
   if device=='desktop':
    shapes=qmb.locator('.djs-shape:not(.djs-label)');before_count=shapes.count()
    source=qmb.locator('[data-flow-shape="bpmn:Task"]').bounding_box()
    target=qmb.locator('#bpmn-canvas').bounding_box()
    for cancel in (True,False):
     qmb.mouse.move(source['x']+source['width']/2,source['y']+source['height']/2)
     qmb.mouse.down()
     qmb.mouse.move(target['x']+450,target['y']+200,steps=20)
     if cancel:qmb.keyboard.press('Escape')
     else:qmb.mouse.move(10,10,steps=20)
     qmb.mouse.up()
     qmb.wait_for_timeout(450)  # Let the bundled modeler's drag click guard expire.
     expect(shapes).to_have_count(before_count)
   for shape in ('bpmn:ExclusiveGateway','bpmn:StartEvent','bpmn:EndEvent'):
    shapes=qmb.locator('.djs-shape:not(.djs-label)');before_count=shapes.count()
    place_shape(qmb,shape,drag=device=='desktop')
    qmb.keyboard.press('Escape')
    expect(shapes).to_have_count(before_count+1)
    qmb.get_by_role('button',name='Rückgängig',exact=True).click()
    expect(shapes).to_have_count(before_count)
   place_shape(qmb,'bpmn:Task',drag=device=='desktop')
   expect(qmb.locator('.djs-shape[data-element-id^="Activity_"]')).to_have_count(1)
   qmb.keyboard.press('Escape')  # Finish the automatic label editor after creating a task.
   qmb.locator('#bpmn-canvas').click(position={'x':300,'y':100})
   expect(qmb.locator('.djs-shape[data-element-id^="Activity_"]')).to_have_count(1)
   qmb.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').click()
   qmb.locator('#bpmn-name').fill('CI Aufgabe '+device)
   qmb.locator('#bpmn-name').press('Tab')
   qmb.get_by_role('button',name='Prozess auswählen',exact=True).click()
   qmb.locator('#flow-link-query').fill(linked_process)
   qmb.locator('.flow-link-option').filter(has_text=linked_process).click()
   preview_document=qmb.locator('#bpmn-config').evaluate('(node)=>JSON.parse(node.textContent).documents.find(item=>item.preview_url).id')
   preview_title=qmb.locator('#bpmn-config').evaluate('(node,id)=>JSON.parse(node.textContent).documents.find(item=>item.id===id).title',preview_document)
   qmb.get_by_role('button',name='Dokument auswählen',exact=True).click()
   document_filters=qmb.locator('#bpmn-config').evaluate('(node,id)=>JSON.parse(node.textContent).documents.find(item=>item.id===id)',preview_document)
   qmb.locator('#flow-link-kind').select_option(document_filters['document_type'])
   qmb.locator('#flow-link-department').select_option(str(document_filters['department_id']))
   qmb.locator('#flow-link-query').fill(preview_title)
   qmb.locator('.flow-link-option').filter(has_text=preview_title).click()
   qmb.get_by_role('button',name='Übernehmen',exact=True).click()
   expect(qmb.locator('#flow-document-current')).to_contain_text(preview_title)
   qmb.locator('#bpmn-description').fill('CI Beschreibung des Arbeitsschritts '+device)
   qmb.locator('#bpmn-description').press('Tab')
   if device=='desktop':
    before_upload=qmb.locator('.viewport').get_attribute('transform')
    qmb.get_by_role('button',name='Dokument auswählen',exact=True).click()
    qmb.get_by_role('button',name='Neues Dokument hochladen',exact=True).click()
    upload_frame=qmb.frame_locator('#flow-upload-frame')
    upload_frame.locator('[name=document_type]').select_option(label='Arbeitsanweisungen')
    upload_frame.locator('[name=number]').fill('CI-STEP-ATTACHMENT')
    upload_frame.locator('[name=title]').fill('CI Begleitdokument zum Prozessschritt')
    upload_frame.locator('[name=department]').select_option(index=1)
    attachment=artifacts/'step-attachment.txt';attachment.write_text('DMS-Anlage aus dem Prozesseditor')
    upload_frame.locator('[name=file]').set_input_files(str(attachment))
    upload_frame.get_by_role('button',name='Hochladen und direkt freigeben',exact=True).click()
    expect(qmb.locator('#flow-upload-panel')).not_to_be_visible()
    qmb.locator('#flow-link-query').fill('CI-STEP-ATTACHMENT')
    expect(qmb.locator('.flow-link-option input')).to_be_checked()
    qmb.get_by_role('button',name='Übernehmen',exact=True).click()
    expect(qmb.locator('#flow-document-current')).to_contain_text('CI-STEP-ATTACHMENT')
    expect(qmb.locator('#flow-document-current')).to_contain_text(preview_title)
    expect(qmb.locator('#bpmn-name')).to_have_value('CI Aufgabe '+device)
    assert qmb.locator('.viewport').get_attribute('transform')==before_upload,'Upload changed the unsaved diagram view'
    qmb.get_by_role('button',name=re.compile('Dokument CI-STEP-ATTACHMENT.* entfernen')).click()
    expect(qmb.locator('#flow-document-current')).not_to_contain_text('CI-STEP-ATTACHMENT')
    qmb.get_by_role('button',name='Rückgängig',exact=True).click()
    expect(qmb.locator('#flow-document-current')).to_contain_text('CI-STEP-ATTACHMENT')
   qmb.get_by_role('button',name='Dokument auswählen',exact=True).click()
   qmb.locator('#flow-link-query').fill(preview_title)
   qmb.locator('.flow-link-option').filter(has_text=preview_title).locator('input').uncheck()
   qmb.get_by_role('button',name='Abbrechen',exact=True).click()
   expect(qmb.locator('#flow-document-current')).to_contain_text(preview_title)
   qmb.get_by_role('button',name='Dokument auswählen',exact=True).click()
   qmb.get_by_role('button',name='Verknüpfung entfernen',exact=True).click()
   expect(qmb.locator('#flow-document-current')).to_have_text('Kein Dokument verknüpft.')
   expect(qmb.locator('#flow-process-current')).to_have_text(linked_process)
   expect(qmb.locator('.flow-link-badge').filter(has_text='▤')).to_have_count(0)
   qmb.get_by_role('button',name='Rückgängig',exact=True).click()
   expect(qmb.locator('#flow-document-current')).to_contain_text(preview_title)
   expect(qmb.locator('.flow-link-badge').filter(has_text='▤')).to_have_count(1)
   qmb.get_by_role('button',name='Wiederholen',exact=True).click()
   expect(qmb.locator('#flow-document-current')).to_have_text('Kein Dokument verknüpft.')
   qmb.get_by_role('button',name='Rückgängig',exact=True).click()
   qmb.get_by_role('button',name='Dokument auswählen',exact=True).click()
   qmb.screenshot(path=str(artifacts/(device+'-link-picker.png')))
   qmb.keyboard.press('Escape')
   expect(qmb.locator('#flow-link-picker')).not_to_be_visible()
   qmb.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').click()
   qmb.get_by_role('button',name='Verbinden',exact=True).click()
   qmb.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').click()
   qmb.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').click()
   expect(qmb.locator('.djs-connection')).to_have_count(1)
   open_tools(qmb)
   qmb.get_by_role('button',name='Prüfen',exact=True).click()
   expect(qmb.locator('#flow-check-list')).to_contain_text('Keine strukturellen Hinweise')
   open_tools(qmb)
   qmb.locator('.flow-layout-menu summary').click()
   qmb.get_by_role('button',name='Alle Elemente dieser Ebene auswählen',exact=True).click()
   expect(qmb.locator('#bpmn-status')).to_have_text('2 Elemente ausgewählt.')
   qmb.get_by_role('button',name='Gleiche Achse',exact=True).click()
   start_box=qmb.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').bounding_box()
   task_box=qmb.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').bounding_box()
   assert abs(start_box['x']+start_box['width']/2-task_box['x']-task_box['width']/2)<2,'Align selection failed'
   open_tools(qmb)
   if qmb.locator('.flow-layout-menu').get_attribute('open') is None:qmb.locator('.flow-layout-menu summary').click()
   qmb.get_by_role('button',name='Von oben nach unten anordnen',exact=True).click()
   expect(qmb.locator('#bpmn-status')).to_contain_text('von oben nach unten angeordnet')
   start_box=qmb.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').bounding_box()
   task_box=qmb.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').bounding_box()
   assert start_box['y']+start_box['height']<task_box['y'],'Vertical flow did not place successor below start'
   qmb.get_by_role('button',name='Rückgängig',exact=True).click()
   expect(qmb.get_by_role('button',name='Wiederholen',exact=True)).to_be_enabled()
   qmb.get_by_role('button',name='Wiederholen',exact=True).click()
   task_box=qmb.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').bounding_box()
   assert task_box['y']>start_box['y']+start_box['height'],'Redo did not restore vertical layout'
   qmb.get_by_role('button',name='Arbeitsstand speichern',exact=True).click()
   expect(qmb.locator('#bpmn-status')).to_have_text('Arbeitsstand gespeichert.')
   qmb.locator('.bpmn-export-menu summary').click()
   with qmb.expect_download() as exported:
    qmb.get_by_role('button',name='BPMN exportieren',exact=True).click()
   qmb.locator('.bpmn-export-menu summary').click()
   download=exported.value
   xml=Path(download.path()).read_text()
   assert 'CI BPMN Start '+device in xml and 'IMS-PROCESS-ID:' in xml and '<bpmn:sequenceFlow' in xml and 'IMS-DOCUMENT-ID:' in xml
   # External XML must use standard BPMN typography, including live imports.
   external_xml=re.sub(r'targetNamespace="[^"]*"','targetNamespace="https://example.test/external-bpmn"',xml,count=1)
   with qmb.expect_file_chooser() as external_import:
    qmb.get_by_role('button',name='BPMN importieren',exact=True).click()
   external_import.value.set_files({'name':'external.bpmn','mimeType':'application/xml','buffer':external_xml.encode()})
   expect(qmb.locator('#bpmn-status')).to_have_text('BPMN importiert. Noch nicht gespeichert.')
   assert qmb.locator('.djs-shape[data-element-id^="Activity_"] .djs-label').first.evaluate("node=>getComputedStyle(node).fontSize==='12px'"),'External BPMN imported with oversized font'
   qmb.once('dialog',lambda dialog:dialog.accept())
   with qmb.expect_file_chooser() as importing:
    qmb.get_by_role('button',name='BPMN importieren',exact=True).click()
   importing.value.set_files({'name':'roundtrip.bpmn','mimeType':'application/xml','buffer':xml.encode()})
   expect(qmb.locator('#bpmn-status')).to_have_text('BPMN importiert. Noch nicht gespeichert.')
   qmb.get_by_role('button',name='Veröffentlichen',exact=True).click()
   expect(qmb.locator('#bpmn-status')).to_have_text('Diagramm veröffentlicht.')
   assert_workspace(qmb)
   qmb.screenshot(path=str(artifacts/(device+'-bpmn-editor.png')),full_page=True)
   reader.goto(base+f'/processes/{parent}/bpmn/')
   expect(reader.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
   expect(reader.get_by_role('button',name='Veröffentlichen',exact=True)).to_have_count(0)
   reader.locator('.bpmn-export-menu summary').click()
   with reader.expect_download() as svg_export:
    reader.get_by_role('button',name='SVG exportieren',exact=True).click()
   assert '<svg' in Path(svg_export.value.path()).read_text()
   reader.locator('.bpmn-export-menu summary').click()
   reader.screenshot(path=str(artifacts/(device+'-bpmn-reader.png')),full_page=True)
   diagram_url=reader.url
   reader.get_by_role('button',name='Vergrößern',exact=True).click()
   reader.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').click()
   expect(reader.locator('#flow-step-title')).to_have_text('CI Aufgabe '+device)
   expect(reader.locator('#flow-step-description')).to_contain_text('CI Beschreibung des Arbeitsschritts '+device)
   expect(reader.locator('#flow-step-documents-title')).to_have_text('Dokumente / Arbeitsanweisungen')
   expect(reader.get_by_role('button',name='Dokument ansehen',exact=True)).to_have_count(2 if device=='desktop' else 1)
   assignment=qmb.context.new_page()
   try:
    assignment.goto(diagram_url)
    assignment.locator('.djs-shape[data-element-id^="Activity_"] .djs-hit-all').click()
    assignment.get_by_role('link',name='Dokumente zuordnen',exact=True).click()
    expect(assignment.locator('#flow-link-picker')).to_be_visible()
    expect(assignment.locator('#flow-link-picker-title')).to_have_text('Dokument auswählen')
    expect(assignment.locator('#flow-link-picker-step')).to_contain_text('CI Aufgabe '+device)
   finally:assignment.close()
   before_preview=reader.locator('.viewport').get_attribute('transform')
   reader.get_by_role('button',name='Dokument ansehen',exact=True).first.click()
   expect(reader.locator('#flow-preview')).to_be_visible()
   expect(reader.frame_locator('#flow-preview-frame').locator('#viewer')).to_be_visible()
   expect(reader.frame_locator('#flow-preview-frame').locator('#status')).to_have_text(re.compile(r'^Seite \d+ von \d+$'))
   reader.screenshot(path=str(artifacts/(device+'-document-preview.png')),full_page=True)
   reader.get_by_role('button',name='Zurück zum Prozess',exact=True).click()
   expect(reader.locator('#flow-preview')).not_to_be_visible()
   assert reader.url==diagram_url
   assert reader.locator('.viewport').get_attribute('transform')==before_preview
   document_number=reader.locator('#bpmn-config').evaluate('(node)=>JSON.parse(node.textContent).documents[0].title.split(" · ")[0]')
   reader.locator('#flow-find').fill(document_number)
   reader.locator('#flow-find-results').get_by_role('button',name='CI Aufgabe '+device,exact=True).click()
   expect(reader.locator('#flow-step-title')).to_have_text('CI Aufgabe '+device)
   reader.locator('#flow-find').fill('')
   expect(reader.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
   reader.get_by_role('button',name='Schrittdetails schließen',exact=True).click()
   reader.get_by_role('button',name='Gesamtansicht',exact=True).click()
   reader.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').click()
   expect(reader.locator('#flow-step-documents')).to_be_visible()
   expect(reader.locator('#flow-step-turtle').get_by_role('heading',name='Input',exact=True)).to_be_visible()
   expect(reader.locator('#flow-step-turtle').get_by_role('heading',name='Output',exact=True)).to_be_visible()
   expect(reader.locator('#flow-step-turtle').get_by_role('link',name='Prozess-Turtle öffnen',exact=True)).to_be_visible()
   saved_box=reader.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').bounding_box()
   reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
   expect(reader).not_to_have_url(base+f'/processes/{parent}/bpmn/')
   reader.go_back()
   expect(reader.locator('#flow-step-title')).to_have_text('CI BPMN Start '+device)
   restored_box=reader.locator('[data-element-id="StartEvent_IMS"] .djs-hit-all').bounding_box()
   assert all(abs(saved_box[key]-restored_box[key])<2 for key in ('x','y','width','height')),'Process position/zoom was not restored'
   assert_workspace(reader)
   reader.get_by_role('button',name='Prozess-Turtle',exact=True).click()
   expect(reader.locator('#flow-info')).to_be_visible()
   expect(reader.locator('.turtle-input')).to_contain_text('CI Input '+device+' Ebene 4')
   expect(reader.locator('.turtle-output')).to_contain_text('CI Output '+device+' Ebene 4')
   expect(reader.locator('.turtle-resources')).to_contain_text('CI Montageplatz')
   expect(reader.locator('.turtle-criteria')).to_contain_text('CI Abnahmekriterien')
   assert reader.locator('#flow-info').evaluate('node=>node.scrollWidth<=node.clientWidth+1'),'Turtle overflows dialog'
   reader.screenshot(path=str(artifacts/(device+'-process-turtle.png')))
   assert_workspace(reader)
   reader.locator('#flow-info-close').click()
   reader.screenshot(path=str(artifacts/(device+'-step-details.png')),full_page=True)
   qmb.goto(base+f'/processes/{parent}/controls/')
   qmb.get_by_role('link',name='Risiko erfassen',exact=True).click()
   qmb.locator('[name=title]').fill('CI Risiko '+device)
   qmb.locator('[name=description]').fill('Fiktives Qualitätsrisiko')
   qmb.locator('[name=probability]').select_option('3')
   qmb.locator('[name=impact]').select_option('5')
   qmb.get_by_role('button',name='Speichern',exact=True).click()
   expect(qmb.get_by_text(re.compile('CI Risiko '+device+' · Hoch'))).to_be_visible()
   qmb.get_by_role('link',name='Kennzahl anlegen',exact=True).click()
   qmb.locator('[name=title]').fill('CI Kennzahl '+device)
   qmb.locator('[name=description]').fill('Fiktive Fehlerquote')
   qmb.locator('[name=source]').fill('CI Stichprobe')
   qmb.locator('[name=unit]').fill('%')
   qmb.locator('[name=direction]').select_option('lte')
   qmb.locator('[name=target]').fill('2')
   qmb.get_by_role('button',name='Speichern',exact=True).click()
   qmb.get_by_text(re.compile('CI Kennzahl '+device+' · Noch kein Messwert')).click()
   qmb.get_by_role('link',name='Messwerte',exact=True).click()
   if not qmb.locator('[name=value]').is_visible():qmb.get_by_text('Messwert erfassen',exact=True).click()
   qmb.locator('[name=value]').fill('1.5')
   qmb.get_by_role('button',name='Messwert speichern',exact=True).click()
   expect(qmb.get_by_text('1,5 %',exact=False)).to_be_visible()
   qmb.screenshot(path=str(artifacts/(device+'-process-measurements.png')),full_page=True)
   qmb.goto(base+f'/processes/{parent}/controls/')
   qmb.get_by_text(re.compile('CI Kennzahl '+device)).click()
   expect(qmb.locator('details.upload-options').filter(has=qmb.locator('summary',has_text='CI Kennzahl '+device)).get_by_text(re.compile('Ziel erreicht'))).to_be_visible()
   qmb.screenshot(path=str(artifacts/(device+'-process-controls.png')),full_page=True)
   qmb.goto(base+'/processes/')
   qmb.locator('.flow-manage > summary').click()
   qmb.get_by_role('button',name='Demo-Prozesse anlegen' if device=='desktop' else 'Demo-Prozesse einblenden',exact=True).click()
   if device=='desktop':
    # Exercise both rendering engines at the landscape size of the reported iPad issue.
    for engine in ('chromium','webkit'):
     ipad_browser=p.webkit.launch() if engine=='webkit' else browser
     ipad_context=ipad_browser.new_context(viewport={'width':1280,'height':800},is_mobile=True,has_touch=True)
     try:
      ipad=ipad_context.new_page();ipad.goto(base+'/processes/')
      expect(ipad.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
      assert_workspace(ipad);assert_fitted(ipad)
      ipad.screenshot(path=str(artifacts/(engine+'-ipad-landscape-map.png')))
      ipad.set_viewport_size({'width':1180,'height':680})
      assert_fitted(ipad)
      ipad.set_viewport_size({'width':820,'height':1180})
      assert_fitted(ipad)
      ipad.set_viewport_size({'width':1280,'height':800})
      assert_fitted(ipad)
      # Pagehide first stores the genuine state; poison it on a different same-origin page.
      ipad.goto(base+'/help/')
      key=ipad.evaluate("Object.keys(sessionStorage).find(key=>key.startsWith('ims-flow:v2:')&&key.endsWith(':single'))")
      assert key,'No persisted diagram camera'
      ipad.evaluate('(key)=>sessionStorage.setItem(key,JSON.stringify({mode:"manual",x:100000,y:100000,zoom:.05}))',key)
      ipad.goto(base+'/processes/')
      expect(ipad.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
      assert_fitted(ipad)
      ipad.get_by_role('button',name='Zoom auf 100 Prozent',exact=True).click()
      expect(ipad.locator('#bpmn-actual')).to_have_text('100 %')
      ipad.get_by_role('button',name='Gesamtansicht',exact=True).click()
      assert_fitted(ipad)
      login(ipad,'pruefer')
      ipad.goto(base+'/processes/?edit=1')
      verify_box_drag(ipad,touch=True,engine=engine)
      ipad.screenshot(path=str(artifacts/(engine+'-ipad-box-drag.png')))
     finally:
      ipad_context.close()
      if engine=='webkit':ipad_browser.close()
   if device=='desktop':
    qmb.locator('#flow-find').fill('instand halten')
    qmb.locator('#flow-find-results').get_by_role('link',name=re.compile('Anlagen instand halten')).click()
    expect(qmb.get_by_role('heading',name='Anlagen instand halten',exact=True)).to_be_visible()
    expect(qmb.locator('.djs-connection')).to_have_count(5)
    expect(qmb.locator('[data-element-id="Decision"]')).to_have_count(1)
    qmb.screenshot(path=str(artifacts/'desktop-industrial-maintenance.png'))
    qmb.goto(base+'/processes/')
    if qmb.locator('#flow-details').is_visible():qmb.locator('#flow-details-close').click()
   qmb.get_by_role('link',name='Diagramm bearbeiten',exact=True).click()
   verify_box_drag(qmb,touch=device=='tablet')
   qmb.screenshot(path=str(artifacts/(device+'-landscape-box-drag.png')))
   # Drill down through a business-process tile, not the editable category frame.
   target=qmb.locator('[data-element-id=HB_STRATEGY] .djs-hit-all')
   if device=='tablet':
    box=target.bounding_box();x,y=box['x']+box['width']/2,box['y']+box['height']/2
    qmb.touchscreen.tap(x,y);qmb.wait_for_timeout(90);qmb.touchscreen.tap(x,y)
   else:target.dblclick()
   expect(qmb).to_have_url(re.compile(r'/processes/\d+/\?edit=1$'))
   expect(qmb.get_by_role('heading',name='Strategische Planung',exact=True)).to_be_visible()
   expect(qmb.locator('#flow-select')).to_be_enabled()
   qmb.go_back();expect(qmb.locator('#flow-select')).to_be_enabled()
   qmb.get_by_role('link',name='Lesefassung',exact=True).first.click()
   expect(qmb.get_by_role('button',name='Managementprozesse',exact=True)).to_be_visible()
   for title in ('Kernprozesse','Unterstützungsprozesse','Sales','Entwicklung','Fertigung','Service'):
    expect(qmb.get_by_role('button',name=title,exact=True)).to_be_visible()
   assert qmb.locator('[data-element-id=HB_CORE] .djs-visual>rect').evaluate("node=>getComputedStyle(node).fill==='rgb(255, 255, 255)'"),'Process landscape must use neutral white shapes'
   qmb.screenshot(path=str(artifacts/(device+'-company-overview.png')))
   reader.goto(base+'/processes/')
   service=reader.get_by_role('button',name='Service',exact=True)
   if device=='tablet':
    box=service.bounding_box();x,y=box['x']+box['width']/2,box['y']+box['height']/2
    reader.touchscreen.tap(x,y);reader.wait_for_timeout(90);reader.touchscreen.tap(x,y)
   else:service.dblclick()
   expect(reader.get_by_role('heading',name='Service',exact=True)).to_be_visible()
   reader.goto(base+'/processes/')
   reader.get_by_role('button',name='Gesamtansicht',exact=True).click()
   reader.locator('#flow-find').fill('Verkauf von Vending-Automaten')
   reader.locator('#flow-find-results').get_by_role('link',name=re.compile('DEMO-SIE-VENDING · Verkauf')).click()
   expect(reader.get_by_role('heading',name='Verkauf von Vending-Automaten',exact=True)).to_be_visible()
   for title in ('Produktion · Vending-Automaten','Fertigung und Montage','Automaten montieren und konfigurieren'):
    reader.get_by_role('button',name=title,exact=True).click()
    reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
    expect(reader.get_by_role('heading',name=title,exact=True)).to_be_visible()
   expect(reader.locator('.process-breadcrumb span[aria-hidden=true]')).to_have_count(6)
   reader.screenshot(path=str(artifacts/(device+'-company-production-drilldown.png')))
   expect(reader.locator('#flow-handoff-input .flow-handoff-value')).to_have_text('Geprüfte Bauteile und Baugruppen für Vending-Automaten')
   expect(reader.locator('#flow-handoff-output .flow-handoff-value')).to_have_text('Montierter und konfigurierter Vending-Automat')
   reader.locator('#flow-handoff-input').get_by_role('link',name=re.compile('Bauteile und Baugruppen fertigen')).click()
   expect(reader.get_by_role('heading',name='Bauteile und Baugruppen fertigen',exact=True)).to_be_visible()
   reader.locator('#flow-handoff-output').get_by_role('link',name=re.compile('Automaten montieren und konfigurieren')).click()
   expect(reader.get_by_role('heading',name='Automaten montieren und konfigurieren',exact=True)).to_be_visible()
   reader.locator('#flow-handoff-output').get_by_role('link',name=re.compile('Endprüfung und Produktionsfreigabe')).click()
   expect(reader.get_by_role('heading',name='Endprüfung und Produktionsfreigabe',exact=True)).to_be_visible()
   expect(reader.locator('#flow-handoff-input .flow-handoff-value')).to_have_text('Montierter und konfigurierter Vending-Automat')
   reader.screenshot(path=str(artifacts/(device+'-demo-linked-handoffs.png')))
   reader.goto(base+'/processes/')
   reader.get_by_role('button',name='Fertigung',exact=True).click()
   reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
   expect(reader.get_by_role('heading',name='Fertigung',exact=True)).to_be_visible()
   for title in ('Herstellung und Montage von Vending-Automaten','Vending-Automaten montieren'):
    reader.get_by_role('button',name=title,exact=True).click()
    reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
    expect(reader.get_by_role('heading',name=title,exact=True)).to_be_visible()
   reader.screenshot(path=str(artifacts/(device+'-handbook-production.png')))
   reader.goto(base+'/processes/')
   for title in ('IT','IT-Infrastruktur betreiben und warten','Netzwerk betreiben'):
    reader.get_by_role('button',name=title,exact=True).click()
    reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
    expect(reader.get_by_role('heading',name=title,exact=True)).to_be_visible()
   expect(reader.get_by_role('button',name='Netzwerk überwachen',exact=True)).to_be_visible()
   expect(reader.get_by_role('button',name='Netzwerkkomponenten warten',exact=True)).to_be_visible()
   reader.screenshot(path=str(artifacts/(device+'-it-infrastructure-drilldown.png')))
   reader.locator('#flow-info-open').click()
   expect(reader.locator('#flow-info .turtle-resources')).to_contain_text('Netzwerkmonitoring')
   expect(reader.locator('#flow-info .turtle-methods')).to_contain_text('Konfigurationen sichern')
   expect(reader.locator('#flow-info .turtle-kpis')).to_contain_text('DEMO: Netzwerkverfügbarkeit')
   reader.screenshot(path=str(artifacts/(device+'-demo-turtle-populated.png')))
   reader.locator('#flow-info-close').click()
   qmb.locator('#flow-find').fill('Automaten fertigen und prüfen')
   qmb.locator('#flow-find-results').get_by_role('link',name=re.compile('Automaten fertigen und prüfen')).click()
   expect(qmb.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
   demo_url=qmb.url
   assert re.search(r'/processes/\d+/$',demo_url)
   qmb.screenshot(path=str(artifacts/(device+'-process-demo.png')),full_page=True)
   reader.goto(demo_url)
   expect(reader.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
   expect(reader.locator('.djs-connection')).to_have_count(3)
   reader.screenshot(path=str(artifacts/(device+'-demo-root-flow.png')),full_page=True)
   for depth in range(3):
    reader.locator('[data-element-id="Step_1"] .djs-hit-all').click()
    reader.get_by_role('link',name='Unterprozess öffnen',exact=True).click()
    expect(reader.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
    expect(reader.locator('.process-breadcrumb [aria-current=page]')).to_have_count(1)
   expect(reader.locator('[data-element-id="Decision"]')).to_have_count(1)
   expect(reader.locator('.djs-connection')).to_have_count(7)
   assert reader.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Demo diagram overflows viewport'
   reader.screenshot(path=str(artifacts/(device+'-demo-work-flow.png')),full_page=True)
   if device=='desktop':
    phone_context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    try:
     phone=phone_context.new_page();phone.goto(reader.url)
     expect(phone.locator('#bpmn-status')).to_have_text('Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht')
     assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Phone page overflow'
     assert_workspace(phone)
     phone.get_by_role('button',name='Vollbild',exact=True).click()
     expect(phone.locator('#bpmn-shell')).to_have_class(re.compile('is-fullscreen'))
     phone.get_by_role('button',name='Schließen',exact=True).click()
     phone.locator('[data-element-id="Prepare"] .djs-hit-all').tap()
     expect(phone.locator('#flow-details')).to_be_visible()
     assert phone.locator('#flow-details').bounding_box()['height']<510
     assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Step details overflow phone viewport'
     close_box=phone.locator('#flow-details-close').bounding_box()
     assert close_box['x']+close_box['width']<=390,'Phone close control is clipped'
     assert_workspace(phone)
     phone.screenshot(path=str(artifacts/'phone-demo-flow.png'))
     phone.locator('#flow-details-close').click()
     phone.set_viewport_size({'width':844,'height':390})
     assert_workspace(phone)
     expect(phone.locator('[data-element-id="Prepare"] .djs-hit-all')).to_be_in_viewport()
     phone.screenshot(path=str(artifacts/'phone-landscape-flow.png'))
    finally:phone_context.close()
   qmb.goto(base+'/processes/')
   qmb.locator('.flow-manage > summary').click()
   expect(qmb.locator('.flow-manage form button')).to_have_count(1)
   qmb.get_by_role('button',name='Demo-Prozesse ausblenden',exact=True).click()
   expect(qmb.get_by_role('button',name=re.compile('Automaten fertigen und prüfen'))).to_have_count(0)
   reader.goto(base+'/processes/')
   expect(reader.get_by_role('button',name=re.compile('Automaten fertigen und prüfen'))).to_have_count(0)
   number='CI-AUTHOR-'+device
   qmb.goto(base+'/management/')
   expect(qmb.get_by_role('heading',name='Verwaltung',exact=True)).to_be_visible()
   expect(qmb.locator('.management-group')).to_have_count(3)
   expect(qmb.locator('.management-policy')).not_to_have_attribute('open','')
   qmb.screenshot(path=str(artifacts/(device+'-management.png')),full_page=True)
   qmb.locator('.management-policy summary').click()
   expect(qmb.get_by_role('button',name='Vorgaben speichern')).to_be_visible()
   assert qmb.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Management overflows viewport'
   qmb.goto(base+'/documents/')
   if device=='desktop':
    assert_aligned(qmb,['#q','#document_type','#department','#standard'])
   else:
    assert_aligned(qmb,['#q','#document_type'])
    assert_aligned(qmb,['#department','#standard'])
   qmb.screenshot(path=str(artifacts/(device+'-filters.png')),full_page=True)
   detail=upload(author,number)
   qmb.bring_to_front()
   expect(qmb.locator('[data-task-summary]')).to_have_attribute('data-pending-approvals','1',timeout=20000)
   qmb.goto(base+'/tasks/');expect(qmb.locator('main')).to_contain_text(number)
   qmb.goto(detail)
   expect(qmb.locator('.detail-toolbar')).to_be_visible()
   assert_aligned(qmb,['button[value=approve]','button[value=reject]'])
   assert qmb.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Detail page overflows viewport'
   qmb.screenshot(path=str(artifacts/(device+'-detail-review.png')),full_page=True)
   qmb.locator('[name=comment]').fill('Bitte ergänzen')
   qmb.locator('button[value=reject]').click()
   author.goto(detail);expect(author.locator('main')).to_contain_text('Bitte ergänzen')
   author.screenshot(path=str(artifacts/(device+'-detail-draft.png')),full_page=True)
   author.get_by_role('link',name='Entwurf und Zuordnungen bearbeiten',exact=True).click()
   expect(author.locator('.edit-sidebar')).to_contain_text('ci.txt')
   assert_aligned(author,['#id_effective_from','#id_classification'])
   author.locator('[name=title]').fill(number+' Dokument aktualisiert')
   assert author.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Edit page overflows viewport'
   author.screenshot(path=str(artifacts/(device+'-edit.png')),full_page=True)
   author.get_by_role('button',name='Entwurf speichern',exact=True).click()
   expect(author.locator('[data-document-status=DRAFT]')).to_be_visible()
   author.locator('button[value=submit]').click()
   qmb.goto(detail);qmb.locator('button[value=approve]').click()
   expect(qmb.locator('button[value=approve]')).to_have_count(0)
   qmb.screenshot(path=str(artifacts/(device+'-detail-approved.png')),full_page=True)
   reader.goto(base+'/documents/');reader.locator('#q').fill(number)
   row=reader.locator('#document-rows tr').filter(has_text=number)
   expect(reader.locator('#document-count')).to_have_text('1')
   expect(reader.locator('#document-pagination button')).to_be_hidden()
   expect(row).to_have_count(1)
   expect(reader.get_by_role('link',name=re.compile('^Dokumentenart'))).to_be_visible()
   expect(row.locator('td').nth(2)).to_have_text('Arbeitsanweisungen')
   expect(row.locator('td')).to_have_count(10)
   expect(row.locator('td').nth(3)).to_have_text('Informationstechnik')
   expect(reader.get_by_role('columnheader',name=re.compile('^Abteilung'))).to_be_visible()
   expect(reader.get_by_role('columnheader',name='Freigabe',exact=True)).to_have_count(0)
   expect(reader.get_by_role('columnheader',name='Status',exact=True)).to_have_count(0)
   expect(row.get_by_role('link',name='Dokumentlink')).to_have_attribute('href',re.compile('/d/arbeitsanweisungen/'))
   if device=='desktop':
    assert_aligned(reader,['#q','#document_type','#department','#standard','.filter-actions button','.filter-actions .button'])
   else:
    assert_aligned(reader,['#q','#document_type'])
    assert_aligned(reader,['#department','#standard'])
    assert_aligned(reader,['.filter-actions button','.filter-actions .button'])
   expect(reader.locator('#status')).to_have_count(0)
   reader.locator('#document_type').select_option(label='Arbeitsanweisungen')
   expect(reader.locator('#document-count')).to_have_text('1')
   reader.get_by_role('link',name=re.compile('^Abteilung')).click()
   expect(reader.locator('th[aria-sort=ascending]')).to_contain_text('Abteilung')
   expect(reader).to_have_url(re.compile('document_type='))
   reader.screenshot(path=str(artifacts/(device+'-catalog.png')),full_page=True)
   help_page=reader.context.new_page()
   help_page.goto(base+'/help/')
   expect(help_page.get_by_role('heading',name='Für IT-Admins',exact=True)).to_be_visible()
   assert help_page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'Help page overflows viewport'
   help_page.screenshot(path=str(artifacts/(device+'-help.png')),full_page=True)
   help_page.close()
   guest_context=browser.new_context(**options);contexts.append(guest_context)
   guest_context.tracing.start(screenshots=True,snapshots=True,sources=True)
   guest=guest_context.new_page();guest.goto(base+'/documents/')
   guest.locator('#q').fill(number)
   expect(guest.locator('#document-count')).to_have_text('1')
   guest_row=guest.locator('#document-rows tr').filter(has_text=number)
   download=guest_context.request.get(base+guest_row.get_by_role('link',name='Herunterladen',exact=True).get_attribute('href'))
   assert download.status==200 and download.body()==b'Synthetic browser fixture'
   guest_row.get_by_role('link',name='Dokumentlink').click()
   expect(guest).to_have_url(re.compile(r'/versions/\d+/files/\d+/viewer/'))
   expect(guest.locator('#pages')).to_have_text(re.compile(r'/\s*1'),timeout=20000)
   permanent_path=row.get_by_role('link',name='Dokumentlink').get_attribute('href')
   row.get_by_role('link',name='Dokumentlink').click()
   expect(reader).to_have_url(re.compile(r'/versions/\d+/files/\d+/viewer/'))
   author.goto(detail)
   author.get_by_role('link',name='Dokumentnummer ändern',exact=True).click()
   changed='CI-RENAMED-'+device
   author.locator('[name=number]').fill(changed)
   author.get_by_role('button',name='Dokumentnummer speichern',exact=True).click()
   guest.goto(base+permanent_path)
   expect(guest.locator('header strong')).to_contain_text(changed)
   own=upload(qmb,'CI-QMB-'+device,True)
   expect(qmb.locator('[data-document-status=APPROVED]')).to_be_visible()
   expect(qmb.locator('main')).to_contain_text('QMB_DIRECT_RELEASE')
   own_link=qmb.get_by_role('link',name='Aktuelle Lesefassung',exact=True).get_attribute('href')
   qmb.get_by_role('button',name='Dokument deaktivieren',exact=True).click()
   expect(qmb.get_by_role('button',name='Dokument reaktivieren',exact=True)).to_be_visible()
   assert guest_context.request.get(base+own_link).status==403
   qmb.get_by_role('button',name='Dokument reaktivieren',exact=True).click()
   assert guest_context.request.get(base+own_link).status==200
   qmb.goto(base+'/documents/')
   qmb.get_by_role('link',name='Alle Dokumentnummern',exact=True).click()
   expect(qmb.get_by_role('heading',name='Alle Dokumentnummern',exact=True)).to_be_visible()
   qmb.locator('#number-search').fill('CI-QMB-'+device)
   qmb.get_by_role('button',name='Filtern',exact=True).click()
   expect(qmb.locator('tbody tr')).to_have_count(1)
   qmb.screenshot(path=str(artifacts/(device+'-numbers.png')),full_page=True)
   reader.goto(base+'/documents/')
   reader.locator('#document_type').select_option(label='Arbeitsanweisungen')
   expect(reader).to_have_url(re.compile('document_type=Arbeitsanweisung'))
   reader.locator('#q').fill('CI-LAZY')
   expect(reader.locator('#document-count')).to_have_text('32')
   expect(reader.locator('#document-rows tr').first).to_contain_text('CI-LAZY-000')
   expect(reader.locator('#document-rows')).not_to_have_attribute('aria-busy','true')
   expect(reader.locator('#document-rows tr')).to_have_count(30)
   reader.locator('.table-wrap').evaluate('(node)=>node.scrollTop=node.scrollHeight')
   expect(reader.locator('#document-rows tr')).to_have_count(32)
   reader.locator('#document-rows tr').last.get_by_role('link',name='Dokumentlink').click()
   expect(reader).to_have_url(re.compile(r'/versions/\d+/files/\d+/viewer/'))
   reader.go_back()
   expect(reader.locator('#document-rows tr')).to_have_count(32)
   reader.get_by_role('link',name=re.compile('^Dokumentnummer')).click()
   expect(reader.locator('th[aria-sort=ascending]')).to_have_count(1)
   reader.get_by_role('link',name=re.compile('^Dokumentnummer')).click()
   expect(reader.locator('#document-rows tr').first).to_contain_text('CI-LAZY-031')
   if device=='tablet':
    qmb.goto(base+'/new/')
    assert qmb.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'Page overflows tablet viewport'
   qmb.screenshot(path=str(artifacts/(device+'-upload.png')),full_page=True)
   print(device+': login, author review/rejection/approval, QMB direct release, stable links, live search, lazy loading and sorting passed.')
  except Exception:
   for index,context in enumerate(contexts):
    for page in context.pages:page.screenshot(path=str(artifacts/f'{device}-{index}-failure.png'),full_page=True)
    context.tracing.stop(path=str(artifacts/f'{device}-{index}-trace.zip'))
   raise
  finally:
   for context in contexts:context.close()
 browser.close()
