/* Local BPMN 2.0 editing; no diagram is sent to an external service. */
(() => {
  'use strict';
  const config = JSON.parse(document.getElementById('bpmn-config').textContent);
  const byId = id => document.getElementById(id);
  const status = (text, error = false) => {
    byId('bpmn-status').textContent = text;
    byId('bpmn-status').dataset.error = String(error);
  };
  const names = {'Create StartEvent':'Startereignis erstellen','Create EndEvent':'Endereignis erstellen','Create Task':'Aufgabe erstellen','Create expanded SubProcess':'Unterprozess erstellen','Create ExclusiveGateway':'Gateway erstellen','Create Pool/Participant':'Pool erstellen','Activate the hand tool':'Verschieben','Activate the lasso tool':'Mehrfachauswahl','Activate the create/remove space tool':'Abstände ändern','Activate the global connect tool':'Verbindung erstellen','Remove':'Entfernen','Change type':'Typ ändern','Connect using Sequence/MessageFlow or Association':'Verbinden','Append Task':'Aufgabe anhängen','Append EndEvent':'Endereignis anhängen','Append Gateway':'Gateway anhängen','Append Intermediate/Boundary Event':'Zwischenereignis anhängen','Add TextAnnotation':'Notiz hinzufügen'};
  const translate = (text, values) => (names[text] || text).replace(/\{([^}]+)\}/g, (_, key) => values && key in values ? values[key] : '{' + key + '}');
  const typography = xml => {
    const root=new DOMParser().parseFromString(xml||'<definitions/>','application/xml').documentElement;
    const native=(root.getAttribute('targetNamespace')||'').startsWith('https://ims.local/');
    const landscape=/IMS-(HANDBOOK-MAP|SIMPLE-LANDSCAPE-V1)/.test(xml||'');
    return {fontSize:native?(landscape?14:15):12,externalSize:native?13:11};
  };
  const initialTypography=typography(config.xml);
  const editor = new BpmnJS({container:'#bpmn-canvas',textRenderer:{defaultStyle:{fontFamily:'Arial, sans-serif',fontSize:initialTypography.fontSize},externalStyle:{fontSize:initialTypography.externalSize}},bpmnRenderer:{defaultFillColor:'#f7fbfc',defaultStrokeColor:'#386c79',defaultLabelColor:'#173b49'},additionalModules:[{translate:['value',translate]}]});
  const loadXML = async xml => {
    const style=typography(xml),renderer=editor.get('textRenderer');
    renderer.getDefaultStyle().fontSize=style.fontSize;
    renderer.getExternalStyle().fontSize=style.externalSize;
    return editor.importXML(xml);
  };
  let ready = false, dirty = false, busy = false, generation = 0, selected = null;
  let viewMode='fit',applyingView=false;
  const buttons = ['bpmn-import-open','bpmn-save','bpmn-publish','bpmn-export','bpmn-svg','bpmn-fit','bpmn-zoom-in','bpmn-zoom-out','bpmn-actual','bpmn-check','bpmn-align','bpmn-size','bpmn-space','bpmn-vertical','bpmn-select-all'];
  const refresh = () => {buttons.forEach(id => {if (byId(id)) byId(id).disabled = !ready || busy;});byId('bpmn-canvas').dispatchEvent(new CustomEvent('bpmn-state',{detail:{ready,busy}}));};
  let published = !config.hasDraft;
  const saveState = () => {
    const label=byId('flow-save-state');if(!label)return;
    label.dataset.dirty=String(dirty);
    label.textContent=dirty?'Ungespeicherte Änderungen':published?'Veröffentlicht':'Arbeitsstand gespeichert · nicht veröffentlicht';
  };
  const markDirty = () => {dirty = true; generation++; saveState(); status('Ungespeicherte Änderungen.');};
  const download = (data, extension, type) => {
    const url = URL.createObjectURL(new Blob([data], {type}));
    const link = document.createElement('a');
    link.href = url; link.download = config.code.replace(/[^a-zA-Z0-9_-]/g, '_') + '.' + extension;
    link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const run = async callback => {
    if (busy) return;
    busy = true; refresh();
    try {await callback();} catch (error) {status(error.message || 'Aktion fehlgeschlagen. Bitte den Stand exportieren und erneut versuchen.', true);}
    finally {busy = false; refresh();}
  };
  const canvas = editor.get('canvas');
  const diagramBounds=()=>BpmnViewport.bounds(editor.get('elementRegistry').getAll().filter(element=>element!==canvas.getRootElement()&&canvas.findRoot(element)===canvas.getRootElement()));
  const zoomLabel=()=>{byId('bpmn-actual').textContent=Math.round(canvas.zoom()*100)+' %';};
  const view=(box)=>{applyingView=true;try{canvas.viewbox(box);zoomLabel();}finally{applyingView=false;}};
  const optimalView=()=>{
    const bounds=diagramBounds(),left=config.edit?(document.querySelector('.flow-stencils')?.offsetWidth||112)+48:24;
    const box=BpmnViewport.fit(bounds,byId('bpmn-canvas').clientWidth,byId('bpmn-canvas').clientHeight,left);
    if(box&&config.edit)box.x=bounds.x-left/box.scale;
    return box;
  };
  const naturalView=()=>{canvas.resized();const box=optimalView();if(box){viewMode='fit';view(box);}};
  let workspaceSize=null;
  const resizeWorkspace=()=>{
    const shell=byId('bpmn-shell'),toolbar=shell.querySelector('.bpmn-toolbar'),utility=shell.querySelector('.flow-utility');
    const shellBox=shell.getBoundingClientRect();
    shell.style.setProperty('--flow-tools-height',Math.round(Math.max(toolbar.getBoundingClientRect().bottom,utility.getBoundingClientRect().bottom)-shellBox.top)+'px');
    shell.style.setProperty('--flow-menu-height',Math.max(80,shell.clientHeight-toolbar.offsetHeight-20)+'px');
    const width=byId('bpmn-canvas').clientWidth,height=byId('bpmn-canvas').clientHeight;
    if(width<1||height<1)return;
    if(!workspaceSize||workspaceSize.width!==width||workspaceSize.height!==height){
      const actual=canvas.viewbox(false),saved={x:actual.x+(workspaceSize?.width||width)/actual.scale/2,y:actual.y+(workspaceSize?.height||height)/actual.scale/2,zoom:actual.scale};
      workspaceSize={width,height};canvas.resized();
      if(ready){
        if(viewMode==='fit'||!BpmnViewport.usable(saved,diagramBounds(),width,height,optimalView()))naturalView();
        else view({x:saved.x-width/saved.zoom/2,y:saved.y-height/saved.zoom/2,width:width/saved.zoom,height:height/saved.zoom});
      }
    }
    if(ready&&!config.edit&&readerSelected&&!restoring)revealSelection(editor.get('elementRegistry').get(readerSelected));
  };
  const fit=()=>{if(!config.edit)closeDetails();naturalView();};
  byId('bpmn-fit').addEventListener('click',fit);
  editor.on('canvas.viewbox.changing',()=>{if(ready&&!restoring&&!applyingView)viewMode='manual';});
  byId('bpmn-actual').addEventListener('click',()=>{
    const box=diagramBounds();if(!box)return;viewMode='manual';
    const width=byId('bpmn-canvas').clientWidth,height=byId('bpmn-canvas').clientHeight;
    view({x:config.edit?box.x-(document.querySelector('.flow-stencils')?.offsetWidth||112)-48:box.x+box.width/2-width/2,y:box.y+box.height/2-height/2,width,height});
  });
  byId('bpmn-zoom-in').addEventListener('click',()=>{canvas.zoom(Math.min(3,canvas.zoom()*1.25));zoomLabel();});
  byId('bpmn-zoom-out').addEventListener('click',()=>{canvas.zoom(Math.max(.01,canvas.zoom()/1.25));zoomLabel();});
  if(!config.edit){
    const shell=byId('bpmn-shell');shell.classList.add('is-reader');
    shell.querySelector('.bpmn-toolbar').prepend(shell.querySelector('.flow-utility'));
    if(config.stateKey==='map')byId('flow-back').hidden=true;
  }
  const fullscreen = () => {
    const enabled = byId('bpmn-shell').classList.toggle('is-fullscreen');
    document.body.classList.toggle('flow-fullscreen-open', enabled);
    byId('bpmn-fullscreen').textContent = enabled ? 'Schließen' : 'Vollbild';
    requestAnimationFrame(resizeWorkspace);
  };
  byId('bpmn-fullscreen').addEventListener('click',fullscreen);
  window.addEventListener('keydown',event => {if (event.key === 'Escape' && !byId('flow-preview').open && !byId('flow-info')?.open && !byId('flow-link-picker')?.open && byId('bpmn-shell').classList.contains('is-fullscreen')) fullscreen();});
  byId('bpmn-export').addEventListener('click', () => run(async () => download((await editor.saveXML({format:true})).xml, 'bpmn', 'application/xml')));
  byId('bpmn-svg').addEventListener('click', () => run(async () => download((await editor.saveSVG()).svg, 'svg', 'image/svg+xml')));
  const linkIds = BpmnTools.linkIds;
  const targets = element => {
    const ids = linkIds(element);
    return [config.processes.find(item => String(item.id) === ids.PROCESS), ...(config.documents || []).filter(item => BpmnTools.documentIds(element).includes(String(item.id)))].filter(Boolean);
  };
  const registry = editor.get('elementRegistry');
  let pointerOrigin=null,pointerMoved=false,singleClickTimer=null,lastTap=null;
  const canvasElement=byId('bpmn-canvas');
  canvasElement.addEventListener('pointerdown',event=>{pointerOrigin={x:event.clientX,y:event.clientY};pointerMoved=false;},true);
  canvasElement.addEventListener('pointerup',()=>{pointerOrigin=null;},true);
  canvasElement.addEventListener('pointercancel',()=>{pointerOrigin=null;pointerMoved=true;lastTap=null;clearTimeout(singleClickTimer);},true);
  canvasElement.addEventListener('pointermove',event=>{if(pointerOrigin&&Math.hypot(event.clientX-pointerOrigin.x,event.clientY-pointerOrigin.y)>8){pointerMoved=true;lastTap=null;clearTimeout(singleClickTimer);}},true);
  const linkedProcess=element=>element?.businessObject?config.processes.find(item=>String(item.id)===linkIds(element).PROCESS):null;
  const openLinkedProcess=(element,explicitDoubleClick=false)=>{
    const process=linkedProcess(element);
    if(!ready||busy||!process||(pointerMoved&&!explicitDoubleClick))return false;
    clearTimeout(singleClickTimer);
    if(!config.edit){readerSelected=element.id;highlight(element);persist();}
    window.location.assign(process.url+(config.edit?'?edit=1':''));
    return true;
  };
  // Expanded groups have native double-click/edit behaviour. Handle an actual
  // browser double-click before it reaches those handlers; a completed click pair
  // is explicit navigation, independent of a preceding pan gesture.
  canvasElement.addEventListener('dblclick',event=>{
    const graphic=event.target.closest?.('.djs-element'),raw=graphic&&registry.get(graphic.dataset.elementId);
    if(openLinkedProcess(raw?.labelTarget||raw,true)){
      event.preventDefault();event.stopImmediatePropagation();
    }
  },true);
  // Run before the modeler's inline-label editing handler on linked boxes.
  editor.on('element.dblclick',2500,event=>{
    clearTimeout(singleClickTimer);
    const element=event.element?.labelTarget||event.element;
    if(openLinkedProcess(element,event.originalEvent?.type==='dblclick')){event.originalEvent?.preventDefault();return false;}
  });

  let readerSelected = null, restoring = true, detailsRequest = null;
  let fingerprint=0;for(const char of config.xml)fingerprint=((fingerprint*31)^char.charCodeAt(0))|0;
  const statePrefix = 'ims-flow:v2:' + document.body.dataset.account + ':';
  const stateKey = () => statePrefix + config.stateKey + ':' + config.edit + ':' + fingerprint+':single';
  const persist = () => {
    if (!ready || restoring || config.edit) return;
    const box = canvas.viewbox();
    try {
      const keys = Object.keys(sessionStorage).filter(key => key.startsWith(statePrefix));
      while (keys.length > 80) sessionStorage.removeItem(keys.shift());
      sessionStorage.setItem(stateKey(),JSON.stringify({x:box.x+box.width/2,y:box.y+box.height/2,zoom:box.scale,mode:viewMode,selected:readerSelected}));
    } catch (_) { /* Navigation remains usable with disabled browser storage. */ }
  };
  let stateTimer;
  editor.on('canvas.viewbox.changed', event => {zoomLabel();clearTimeout(stateTimer);stateTimer=setTimeout(persist,150);});
  window.addEventListener('pagehide',persist);
  window.addEventListener('pageshow',event => {if (event.persisted && ready) restore();});
  const restore = () => {
    if (config.edit) return;
    try {
      const state = JSON.parse(sessionStorage.getItem(stateKey()) || 'null');
      if(!state||!['manual','fit'].includes(state.mode))return;
      const width=byId('bpmn-canvas').clientWidth,height=byId('bpmn-canvas').clientHeight;
      if(state.mode==='fit')naturalView();
      else if(BpmnViewport.usable(state,diagramBounds(),width,height,optimalView())){
        viewMode='manual';view({x:state.x-width/state.zoom/2,y:state.y-height/state.zoom/2,width:width/state.zoom,height:height/state.zoom});
      }else return;
      if (state.selected && registry.get(state.selected)) openElement(registry.get(state.selected),false);
    } catch (_) { /* Ignore outdated or malformed view state. */ }
  };
  const focusElement = element => {
    const box=canvas.viewbox();
    const x=element.x ?? element.waypoints?.[0]?.x ?? box.x, y=element.y ?? element.waypoints?.[0]?.y ?? box.y;
    canvas.viewbox({x:x+(element.width||0)/2-box.width/2,y:y+(element.height||0)/2-box.height/2,width:box.width,height:box.height});
  };
  const highlight = element => {
    for (const entry of registry.getAll().filter(item=>registry.getGraphics(item))) for (const marker of ['flow-selected','flow-neighbour','flow-active']) canvas.removeMarker(entry,marker);
    for (const entry of registry.getAll()) {const graphic=registry.getGraphics(entry);if(graphic?.getAttribute('role')==='button')graphic.setAttribute('aria-pressed',String(entry===element));}
    if (!element) return;
    canvas.addMarker(element,'flow-selected');
    for (const edge of registry.getAll().filter(item=>item.type==='bpmn:SequenceFlow' && (item.source===element || item.target===element))) {
      canvas.addMarker(edge,'flow-active');const other=edge.source===element?edge.target:edge.source;
      if (other) canvas.addMarker(other,'flow-neighbour');
    }
  };
  const revealSelection = element => {
    const panel=byId('flow-details');
    if(!element||!panel||panel.hidden)return;
    const node=registry.getGraphics(element)?.getBoundingClientRect();if(!node)return;
    const area=byId('bpmn-canvas').getBoundingClientRect(),details=panel.getBoundingClientRect(),box=canvas.viewbox();
    const bottom=window.matchMedia('(max-width:600px)').matches?details.top:area.bottom;
    const right=window.matchMedia('(max-width:600px)').matches?area.right:details.left;
    let dx=0,dy=0;
    if(node.right>right-12||node.left<area.left+12)dx=(node.left+node.right-area.left-right)/2/box.scale;
    if(node.bottom>bottom-12||node.top<area.top+12)dy=(node.top+node.bottom-area.top-bottom)/2/box.scale;
    if(dx||dy)view({x:box.x+dx,y:box.y+dy,width:box.width,height:box.height});
  };
  if(byId('flow-handoffs-toggle')){
    const panels=[byId('flow-handoff-input'),byId('flow-handoff-output')];
    byId('flow-handoffs-toggle').addEventListener('click',()=>{
      const hidden=byId('bpmn-shell').querySelector('.bpmn-workspace').classList.toggle('handoffs-hidden');
      panels.forEach(panel=>panel.hidden=hidden);byId('flow-handoffs-toggle').setAttribute('aria-expanded',String(!hidden));
      requestAnimationFrame(resizeWorkspace);
    });
    const compact=matchMedia('(max-width:700px)'),adapt=()=>panels.forEach(panel=>panel.querySelector('details').open=!compact.matches);
    adapt();compact.addEventListener('change',adapt);
  }
  if(byId('flow-info-open'))byId('flow-info-open').addEventListener('click',()=>byId('flow-info').showModal());
  if(byId('flow-info-close'))byId('flow-info-close').addEventListener('click',()=>byId('flow-info').close());
  if(config.showTurtle&&byId('flow-info'))byId('flow-info').showModal();
  if(byId('flow-checks-close'))byId('flow-checks-close').addEventListener('click',()=>{byId('flow-checks').hidden=true;});
  const closeDetails = () => {clearTimeout(singleClickTimer);if (detailsRequest) detailsRequest.abort();byId('flow-details').hidden=true;readerSelected=null;highlight(null);persist();};
  if (byId('flow-details-close')) byId('flow-details-close').addEventListener('click',closeDetails);
  if (!config.edit) for (const summary of document.querySelectorAll('.flow-manage > summary,.bpmn-export-menu > summary')) summary.addEventListener('click',()=>{if(!summary.parentElement.open)closeDetails();});
  const preview = item => {
    persist();byId('flow-preview-title').textContent=item.title;
    byId('flow-preview-open').href=item.url;
    byId('flow-preview-frame').src=item.preview_url;
    byId('flow-preview').showModal();
  };
  const closePreview = () => {byId('flow-preview').close();byId('flow-preview-frame').removeAttribute('src');};
  byId('flow-preview-close').addEventListener('click',closePreview);
  byId('flow-preview-open').addEventListener('click',()=>{persist();closePreview();});
  byId('flow-preview').addEventListener('cancel',() => byId('flow-preview-frame').removeAttribute('src'));
  const openElement = (element,move=false) => {
    clearTimeout(singleClickTimer);
    if (!element || !element.businessObject || element===canvas.getRootElement()) {closeDetails();return;}
    if (detailsRequest) detailsRequest.abort();
    readerSelected=element.id;highlight(element);
    if (move) focusElement(element);
    const panel=byId('flow-details');panel.hidden=false;
    byId('flow-step-title').textContent=element.businessObject.name || 'Prozessschritt';
    const kind=element.type.replace('bpmn:','');
    byId('flow-step-type').textContent=({Task:'Aufgabe',CallActivity:'Verknüpfter Prozess',ExclusiveGateway:'Entscheidung',StartEvent:'Beginn',EndEvent:'Ende',SubProcess:'Unterprozess'})[kind] || 'Prozessschritt';
    const turtle=byId('flow-step-turtle');turtle.replaceChildren();turtle.hidden=true;
    const description=byId('flow-step-description');
    description.textContent=BpmnTools.description(element);
    const actions=byId('flow-step-actions');actions.replaceChildren();
    const ids=linkIds(element);
    const process=config.processes.find(item=>String(item.id)===ids.PROCESS);
    const documentTargets=(config.documents||[]).filter(item=>BpmnTools.documentIds(element).includes(String(item.id))&&item.available!==false);
    const action=(title,item,callback,container=actions) => {
      const note=document.createElement('p');note.className='flow-target-title';note.textContent=item.title;container.append(note);
      const button=document.createElement(callback?'button':'a');button.className='button';button.textContent=title;
      if(callback)button.addEventListener('click',callback);else {button.href=item.url;button.addEventListener('click',persist);}
      container.append(button);
    };
    const documents=byId('flow-step-document-list');
    const renderDocuments=(inherited=[],loading=false)=>{
      documents.replaceChildren();
      const available=new Map(documentTargets.map(item=>[String(item.id),item]));
      for(const item of inherited)if(item.available!==false)available.set(String(item.id),item);
      for(const item of available.values())action(item.preview_url?'Dokument ansehen':'Dokument öffnen',item,item.preview_url?()=>preview(item):null,documents);
      if(!available.size){const note=document.createElement('p');note.className='muted';note.textContent=loading?'Prozessdokumente werden geladen …':'Keine freigegebenen Dokumente oder Arbeitsanweisungen zugeordnet.';documents.append(note);}
      if(config.canEdit){const link=document.createElement('a');link.className='button secondary';link.href=config.url+'?edit=1&element='+encodeURIComponent(element.id)+'&documents=1';link.textContent='Dokumente zuordnen';documents.append(link);}
    };
    renderDocuments([],!!process);
    if(process) {
      turtle.hidden=false;turtle.textContent='Input und Output werden geladen …';
      action('Unterprozess öffnen',process);
      detailsRequest=new AbortController();
      fetch(process.info_url,{credentials:'same-origin',signal:detailsRequest.signal,cache:'no-store'}).then(response=>response.ok?response.json():null).then(info=>{
        if(readerSelected!==element.id)return;
        if(!info)throw new Error('Prozess nicht zugänglich.');
        renderDocuments(info.documents||[]);
        if(!description.textContent)description.textContent=info.description||'';
        turtle.replaceChildren();
        const field=(label,value,container=turtle)=>{const heading=document.createElement('h3'),text=document.createElement('p');heading.textContent=label;text.textContent=value||'Nicht hinterlegt.';container.append(heading,text);};
        field('Input',info.inputs);field('Output',info.outputs);
        if(info.parent){
          const heading=document.createElement('h3'),link=document.createElement('a');
          heading.textContent='Übergeordneter Prozess';link.textContent=info.parent.title;link.href=info.parent.url;
          turtle.append(heading,link);
        }
        for(const [label,items,key] of [['Output vorgelagerter Prozesse',info.previous,'outputs'],['Input nachgelagerter Prozesse',info.following,'inputs']]){
          if(!items?.length)continue;
          const group=document.createElement('section'),heading=document.createElement('h3');heading.textContent=label;group.append(heading);
          for(const item of items){const link=document.createElement('a'),text=document.createElement('p');link.textContent=item.title;link.href=item.url+'?turtle=1';text.textContent=item[key]||'Nicht hinterlegt.';group.append(link,text);}
          turtle.append(group);
        }
        const link=document.createElement('a');link.className='button secondary';link.href=info.url+'?turtle=1';link.textContent='Prozess-Turtle öffnen';turtle.append(link);
      }).catch(error=>{if(readerSelected===element.id&&error.name!=='AbortError'){turtle.textContent='Turtle-Angaben konnten nicht geladen werden.';renderDocuments();const note=document.createElement('p');note.textContent='Zusätzliche Prozessdokumente konnten nicht geladen werden.';documents.append(note);}});
    }
    if((ids.PROCESS&&!process)||(BpmnTools.documentIds(element).length>documentTargets.length)) {const text=document.createElement('p');text.textContent='Eine Verknüpfung ist derzeit nicht zugänglich.';actions.append(text);}
    if(!process&&!documentTargets.length&&!Object.keys(ids).length&&!description.textContent)description.textContent='Für diesen Schritt sind noch keine zusätzlichen Informationen hinterlegt.';
    const neighbours=byId('flow-neighbours');neighbours.replaceChildren();
    for(const [label,edges] of [['Vorher',element.incoming||[]],['Danach',element.outgoing||[]]]) {
      const nodes=edges.filter(edge=>edge.type==='bpmn:SequenceFlow').map(edge=>label==='Vorher'?edge.source:edge.target);
      if(nodes.length) {const heading=document.createElement('h3');heading.textContent=label;neighbours.append(heading);}
      for(const node of nodes) {const button=document.createElement('button');button.className='secondary';button.textContent=node.businessObject.name||'Prozessschritt';button.addEventListener('click',()=>openElement(node,true));neighbours.append(button);}
    }
    if(!restoring)revealSelection(element);
    persist();
  };
  byId('flow-back').addEventListener('click',() => {
    persist();
    if (document.referrer && new URL(document.referrer).origin===location.origin && history.length>1) history.back();
    else window.location.assign(config.parent_url || '/processes/');
  });
  let searchTimer;
  const searchResults=document.createElement('div');searchResults.id='flow-find-results';searchResults.className='flow-find-results';searchResults.hidden=true;byId('flow-find').parentElement.after(searchResults);
  byId('flow-find').addEventListener('input',()=>{
    clearTimeout(searchTimer);searchTimer=setTimeout(()=>{
      const term=byId('flow-find').value.trim().toLocaleLowerCase('de');searchResults.replaceChildren();searchResults.hidden=!term;
      if(!term){byId('flow-find-count').textContent='';return;}
      const matches=registry.getAll().filter(e=>!e.labelTarget && e.businessObject && e!==canvas.getRootElement() && BpmnTools.searchable(e,config.processes,config.documents||[]).includes(term));
      const matchedProcesses=new Set(matches.map(e=>linkIds(e).PROCESS));
      const external=config.processes.filter(p=>p.title.toLocaleLowerCase('de').includes(term)&&!matchedProcesses.has(String(p.id)));
      byId('flow-find-count').textContent=(matches.length+external.length)+' Treffer';
      for(const element of matches.slice(0,30)) {const button=document.createElement('button');button.className='secondary';button.textContent=element.businessObject.name||'Prozessschritt';button.addEventListener('click',()=>{focusElement(element);if(config.edit)editor.get('selection').select(element);else openElement(element);searchResults.hidden=true;});searchResults.append(button);}
      for(const item of external.slice(0,Math.max(0,30-matches.length))) {const link=document.createElement('a');link.href=item.url;link.textContent=item.title;link.addEventListener('click',persist);searchResults.append(link);}
      if(!matches.length&&!external.length) {const link=document.createElement('a');link.href='/documents/?q='+encodeURIComponent(term);link.textContent='In der Dokumentenübersicht suchen';searchResults.append(link);}
    },180);
  });
  const annotate = () => {
    const registry = editor.get('elementRegistry');
    editor.get('overlays').remove({type:'ims-link'});
    for (const element of registry.getAll()) {
      if (element.labelTarget || !element.businessObject || element.type === 'bpmn:Process') continue;
      const links = targets(element), graphic = registry.getGraphics(element);
      if (!graphic) continue;
      graphic.classList.toggle('ims-linked',links.length > 0);
      graphic.classList.toggle('ims-handbook',element.id.startsWith('HB_'));
      const group=linkedProcess(element)?.group;
      for(const name of ['management','core','support'])graphic.classList.toggle('ims-group-'+name,group===name);
      if (!config.edit && element.type!=='bpmn:SequenceFlow') {
        graphic.setAttribute('tabindex','0');graphic.setAttribute('role','button');graphic.setAttribute('aria-label',(element.id.startsWith('HB_')&&linkedProcess(element)?.name) || element.businessObject.name || links[0]?.title || 'Prozessschritt');
        graphic.onkeydown = event => {if (event.key === 'Enter' || event.key === ' ') {event.preventDefault();openElement(element);byId('flow-step-title').focus();}};
      }
      if (links.length && !element.waypoints && !element.di?.isExpanded) {
        const indicators=document.createElement('span');indicators.className='flow-link-indicators';
        const process=linkedProcess(element),count=BpmnTools.documentIds(element).length;
        if(process){const badge=document.createElement('span');badge.className='flow-link-badge';badge.textContent='↳';badge.title='Unterprozess: '+process.title+' · per Doppelklick öffnen';badge.setAttribute('aria-label',badge.title);indicators.append(badge);}
        if(count){
          const badge=document.createElement(config.edit?'span':'button');badge.className='flow-link-badge';badge.textContent='▤ '+count;
          badge.title=count+' verknüpfte Dokumente';badge.setAttribute('aria-label',badge.title);
          if(!config.edit){badge.type='button';badge.addEventListener('pointerdown',event=>event.stopPropagation());badge.addEventListener('dblclick',event=>event.stopPropagation());badge.addEventListener('click',event=>{event.stopPropagation();openElement(element,true);byId('flow-step-title').focus();});}
          indicators.append(badge);
        }
        editor.get('overlays').add(element,'ims-link',{position:{bottom:14,right:8},html:indicators});
      }
    }
  };
  if (config.edit) {
    const properties=document.querySelector('.bpmn-properties');
    const setProperties = enabled => {properties.classList.toggle('is-open',enabled);byId('flow-properties-toggle').setAttribute('aria-expanded',String(enabled));};
    byId('flow-properties-toggle').addEventListener('click',()=>{setProperties(!properties.classList.contains('is-open'));document.querySelector('.flow-edit-menu').open=false;});
    byId('flow-properties-close').addEventListener('click',()=>setProperties(false));
    byId('bpmn-canvas').addEventListener('bpmn-touch-picked',event=>{
      const element=registry.get(event.detail?.elementId)||selected,show=()=>{if(matchMedia('(max-width:900px)').matches)setProperties(true);};
      clearTimeout(singleClickTimer);
      if(!linkedProcess(element)){lastTap=null;show();return;}
      const now=performance.now();
      if(lastTap?.id===element.id&&now-lastTap.time<350){lastTap=null;openLinkedProcess(element);}
      else{lastTap={id:element.id,time:now};singleClickTimer=setTimeout(show,350);}
    });
    editor.on('commandStack.changed', () => {
      markDirty();annotate();
      if(selected && registry.get(selected.id)===selected){
        if(document.activeElement!==byId('bpmn-description'))byId('bpmn-description').value=BpmnTools.description(selected);
        byId('bpmn-selection').textContent=selected.businessObject.name || 'Element ohne Bezeichnung';
        if(document.activeElement!==byId('bpmn-name'))byId('bpmn-name').value=selected.businessObject.name || '';
      }
    });
    const check = () => {
      const landscape=(canvas.getRootElement()?.businessObject?.documentation||[]).some(doc=>/^IMS-(HANDBOOK-MAP|SIMPLE-LANDSCAPE-V1)/.test(doc.text||''));
      const found=BpmnTools.issues(registry.getAll(),config.processes,config.documents||[],{landscape});
      byId('flow-checks').hidden=false;byId('flow-check-list').replaceChildren();
      if(!found.length)byId('flow-check-list').textContent='Keine strukturellen Hinweise gefunden. Die fachliche Prüfung bleibt erforderlich.';
      for(const issue of found){const button=document.createElement('button');button.className='secondary';button.textContent=issue.text;button.addEventListener('click',()=>{const element=registry.get(issue.id);if(element){focusElement(element);editor.get('selection').select(element);}});byId('flow-check-list').append(button);}
      return found;
    };
    byId('bpmn-check').addEventListener('click',check);
    const layoutSelection = minimum => {
      const shapes=editor.get('selection').get().filter(e=>!e.waypoints&&!e.labelTarget&&!e.host&&e.parent);
      if(shapes.length<minimum || new Set(shapes.map(e=>e.parent)).size>1) {status('Mindestens '+minimum+' Elemente derselben Ebene auswählen.',true);return null;}
      return shapes;
    };
    for(const id of ['bpmn-check','bpmn-align','bpmn-size','bpmn-space','bpmn-new'])byId(id).addEventListener('click',()=>{document.querySelector('.flow-edit-menu').open=false;});
    byId('bpmn-canvas').addEventListener('pointerdown',()=>{document.querySelector('.flow-edit-menu').open=false;});
    byId('bpmn-select-all').addEventListener('click',()=>{const shapes=registry.getAll().filter(e=>e.parent===canvas.getRootElement()&&!e.waypoints&&!e.labelTarget&&!e.host);editor.get('selection').select(shapes);status(shapes.length+' Elemente ausgewählt.');});
    byId('bpmn-align').addEventListener('click',()=>{const shapes=layoutSelection(2);if(shapes)editor.get('alignElements').trigger(shapes,'center');});
    byId('bpmn-space').addEventListener('click',()=>{const shapes=layoutSelection(3);if(shapes)editor.get('distributeElements').trigger(shapes,'vertical');});
    function ResizeGroup(modeling){this.preExecute=context=>{for(const shape of context.shapes)modeling.resizeShape(shape,{x:shape.x,y:shape.y,width:context.width,height:context.height});};this.execute=()=>{};this.revert=()=>{};}
    ResizeGroup.$inject=['modeling'];editor.get('commandStack').registerHandler('ims.resize',ResizeGroup);
    function VerticalGroup(modeling){this.preExecute=context=>{
      for(const item of context.positions)modeling.moveShape(item.shape,{x:item.x-item.shape.x,y:item.y-item.shape.y},item.shape.parent,{layout:false});
      for(const edge of context.edges)modeling.layoutConnection(edge,{preferredLayouts:['v:v']});
    };this.execute=()=>{};this.revert=()=>{};}
    VerticalGroup.$inject=['modeling'];editor.get('commandStack').registerHandler('ims.vertical',VerticalGroup);
    byId('bpmn-vertical').addEventListener('click',()=>{
      const selection=editor.get('selection').get().filter(e=>!e.waypoints&&!e.labelTarget&&!e.host);
      const shapes=selection.length>1?selection:registry.getAll().filter(e=>e.parent===canvas.getRootElement()&&!e.waypoints&&!e.labelTarget&&!e.host);
      if(shapes.some(e=>e.parent!==shapes[0].parent)){status('Elemente derselben Ebene auswählen.',true);return;}
      const ids=new Set(shapes.map(e=>e.id)),edges=registry.getAll().filter(e=>e.waypoints&&(ids.has(e.source?.id)||ids.has(e.target?.id)));
      editor.get('commandStack').execute('ims.vertical',{positions:BpmnTools.verticalLayout([...shapes,...edges]),edges});
      document.querySelector('.flow-edit-menu').open=false;naturalView();status('Ablauf von oben nach unten angeordnet. Rückgängig ist möglich.');
    });
    byId('bpmn-size').addEventListener('click',()=>{
      const shapes=layoutSelection(2);if(!shapes)return;
      if(shapes.some(e=>!(/Task$/.test(e.type)||e.type==='bpmn:CallActivity'))){status('Gleiche Größe ist für Aufgaben und aufgerufene Prozesse verfügbar.',true);return;}
      editor.get('commandStack').execute('ims.resize',{shapes,width:Math.max(120,shapes[0].width),height:Math.max(80,shapes[0].height)});
    });
    editor.on('selection.changed', event => {
      selected = event.newSelection.length === 1 ? (event.newSelection[0].labelTarget || event.newSelection[0]) : null;
      const usable = !!(selected && selected.businessObject && selected.type.startsWith('bpmn:'));
      clearTimeout(singleClickTimer);
      if(usable&&!byId('bpmn-shell').dataset.shapeDragging&&window.matchMedia('(max-width:900px)').matches)singleClickTimer=setTimeout(()=>setProperties(true),350);
      byId('bpmn-name').disabled = !usable;byId('bpmn-description').disabled=!usable;byId('bpmn-description').value=usable?BpmnTools.description(selected):'';
      byId('bpmn-selection').textContent = usable ? selected.businessObject.name || 'BPMN-Element' : 'Element im Diagramm auswählen.';
      byId('bpmn-name').value = usable ? selected.businessObject.name || '' : '';
    });
    byId('bpmn-name').addEventListener('change', event => {
      if (selected) editor.get('modeling').updateProperties(selected, {name:event.target.value});
    });
    byId('bpmn-description').addEventListener('change',event=>{
      if(!selected)return;
      const docs=(selected.businessObject.documentation||[]).filter(doc=>/^IMS-(PROCESS|DOCUMENT)-ID:/.test(doc.text||''));
      if(event.target.value.trim())docs.push(editor.get('moddle').create('bpmn:Documentation',{text:event.target.value.trim()}));
      editor.get('modeling').updateProperties(selected,{documentation:docs});
    });
    const updateLink = (kind,value,element = selected) => {
      if (!element) return;
      const marker = new RegExp('^IMS-' + kind + '-ID:\\d+$');
      const docs = (element.businessObject.documentation || []).filter(doc => !marker.test(doc.text || ''));
      for(const id of (Array.isArray(value)?value:[value]).filter(Boolean))docs.push(editor.get('moddle').create('bpmn:Documentation',{text:'IMS-' + kind + '-ID:' + id}));
      editor.get('modeling').updateProperties(element,{documentation:docs});
    };
    BpmnEditor({editor,config,getSelection:() => selected,updateLink,status});
    for (const [id, publish] of [['bpmn-save',false],['bpmn-publish',true]]) byId(id).addEventListener('click', () => run(async () => {
      if(publish && check().length && !confirm('Es gibt Modellierungshinweise. Trotzdem veröffentlichen?'))return;
      const token = generation;
      const xml = (await editor.saveXML({format:true})).xml;
      const response = await fetch(config.url, {method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRFToken':document.querySelector('[name=csrfmiddlewaretoken]').value},body:JSON.stringify({xml,expected:config.expected,publish,reason:byId('bpmn-reason').value})});
      let result;
      try {result = await response.json();} catch (_) {throw new Error('Serverantwort ungültig. Sitzung prüfen und vor dem Neuladen BPMN exportieren.');}
      if (!response.ok) throw new Error(result.error || 'Speichern fehlgeschlagen.');
      config.expected = result.version;
      if (generation === token) dirty = false;
      published=publish;saveState();
      status(result.message + (dirty ? ' Weitere lokale Änderungen sind noch nicht gespeichert.' : ''));
    }));
    byId('bpmn-import-open').addEventListener('click',()=>byId('bpmn-import').click());
    byId('bpmn-import').addEventListener('change', event => run(async () => {
      const file = event.target.files[0]; event.target.value = '';
      if (!file) return;
      if (file.size > 2097152) throw new Error('Datei darf höchstens 2 MiB groß sein.');
      if (dirty && !confirm('Ungespeicherten Zeichenstand durch den Import ersetzen?')) return;
      const xml = await file.text();
      if (/<!DOCTYPE|<!ENTITY/i.test(xml)) throw new Error('DTD und XML-Entitäten sind nicht erlaubt.');
      const old = (await editor.saveXML({format:true})).xml;
      try {
        const result = await loadXML(xml);
        if (result.warnings.length && !confirm('Import enthält ' + result.warnings.length + ' Hinweise. Nicht unterstützte Elemente/Erweiterungen können entfallen. Import trotzdem übernehmen?')) {
          await loadXML(old); return;
        }
        fit(); annotate(); markDirty(); status('BPMN importiert. Noch nicht gespeichert.' + (result.warnings.length ? ' Importhinweise: ' + result.warnings.map(w => w.message).join('; ') : ''));
      } catch (error) {
        await loadXML(old);
        throw new Error('Import fehlgeschlagen; bisheriges Diagramm wiederhergestellt. ' + error.message);
      }
    }));
    byId('bpmn-new').addEventListener('click', () => run(async () => {
      if (!confirm('Neuen lokalen Zeichenstand beginnen? Vorhandenen Stand bei Bedarf zuerst exportieren.')) return;
      await editor.createDiagram(); fit(); markDirty();
    }));
    window.addEventListener('beforeunload', event => {if (dirty) {event.preventDefault(); event.returnValue = '';}});
  } else {
    editor.on('element.click',event=>{
      clearTimeout(singleClickTimer);
      if(pointerMoved)return;
      const element=event.element.labelTarget||event.element;
      // Opening the details may pan a right-hand box. Wait for a possible second
      // click before changing its screen position, so a double click stays on it.
      if(linkedProcess(element)){closeDetails();singleClickTimer=setTimeout(()=>openElement(element),350);}
      else openElement(element);
    });
    canvasElement.addEventListener('touchend',event=>{
      if(pointerMoved||event.touches.length)return;
      const graphic=event.target.closest?.('.djs-element'),raw=graphic&&registry.get(graphic.dataset.elementId),element=raw?.labelTarget||raw;
      if(!linkedProcess(element)){lastTap=null;return;}
      const now=performance.now();
      if(lastTap?.id===element.id&&now-lastTap.time<350){
        lastTap=null;if(openLinkedProcess(element)){event.preventDefault();event.stopPropagation();}
      }else lastTap={id:element.id,time:now};
    },{passive:false});
  }
  const workspaceObserver=new ResizeObserver(()=>requestAnimationFrame(resizeWorkspace));
  for(const element of [byId('bpmn-canvas'),document.querySelector('.bpmn-workspace'),document.querySelector('.bpmn-toolbar'),document.querySelector('.flow-utility'),byId('flow-details')].filter(Boolean))workspaceObserver.observe(element);
  resizeWorkspace();
  run(async () => {
    if (!config.xml) {status('Noch keine Prozesse oder veröffentlichten Diagramme vorhanden.'); return;}
    const result = await loadXML(config.xml);
    ready = true; naturalView(); annotate(); dirty = !!config.initialDirty;saveState();restore();restoring=false;
    status(result.warnings.length ? 'Diagramm geladen mit Hinweisen: ' + result.warnings.map(w => w.message).join('; ') : config.edit ? 'Editor bereit. Änderungen werden nicht automatisch gespeichert.' : 'Lesefassung · Schritte anklicken · Ziehen verschiebt die Ansicht');
    if(config.initialDirty){status('Unternehmensstruktur geladen. Noch nicht gespeichert oder veröffentlicht.');const url=new URL(location.href);url.searchParams.delete('structure');history.replaceState(null,'',url.pathname+url.search+url.hash);}
    if(config.edit){
      const params=new URLSearchParams(location.search),element=registry.get(params.get('element'));
      if(element&&!element.waypoints&&element!==canvas.getRootElement()){
        editor.get('selection').select(element);focusElement(element);
        if(!document.querySelector('.bpmn-properties').classList.contains('is-open'))byId('flow-properties-toggle').click();
        if(params.get('documents')==='1'){
          const openPicker=event=>{if(!event.detail.ready||event.detail.busy)return;canvasElement.removeEventListener('bpmn-state',openPicker);if(!byId('flow-document-pick').disabled)byId('flow-document-pick').click();};
          canvasElement.addEventListener('bpmn-state',openPicker);
        }
      }
    }
    byId('bpmn-canvas').dispatchEvent(new CustomEvent('bpmn-ready'));
  });
})();
