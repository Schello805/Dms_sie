/* Basic flowchart tools on the bundled BPMN modeler; all edits use its undo stack. */
(() => {
  'use strict';
  window.BpmnEditor = ({editor, config, getSelection, updateLink, status}) => {
    const byId = id => document.getElementById(id);
    const shell = byId('bpmn-shell'), dialog = byId('flow-link-picker');
    const stack = editor.get('commandStack'), registry = editor.get('elementRegistry');
    let ready = false, busy = false, picker = null, visible = 40;
    let inputMode='select',touchShape=null,mouseShape=null;
    const dragging=editor.get('dragging'),hand=editor.get('handTool');
    const setMode=mode=>{
      dragging.cancel();editor.get('toolManager').setActive(null);inputMode=mode;
      byId('flow-select').setAttribute('aria-pressed',String(mode==='select'));
      byId('flow-pan').setAttribute('aria-pressed',String(mode==='pan'));
      shell.dataset.inputMode=mode;
      if(mode==='pan')hand.activateHand(null,false,true);
      status(mode==='pan'?'Ansicht verschieben: Ziehen bewegt den Bildausschnitt.':'Kästchen verschieben: direkt am Kästchen ziehen. Freie Fläche verschiebt die Ansicht.');
    };
    byId('flow-select').addEventListener('click',()=>{if(ready&&!busy)setMode('select');});
    byId('flow-pan').addEventListener('click',()=>{if(ready&&!busy)setMode('pan');});
    shell.dataset.inputMode='select';
    // The native move service listens to mouse events. Route a touch beginning on a
    // shape to the same service before the canvas touch recognizer starts panning.
    byId('bpmn-canvas').addEventListener('touchstart',event=>{
      if(!ready||busy||event.touches.length!==1)return;
      if(inputMode==='pan'){hand.activateMove(event);event.preventDefault();event.stopImmediatePropagation();return;}
      if(dragging.context())return;
      const graphic=event.target.closest?.('.djs-element'),element=graphic&&registry.get(graphic.dataset.elementId);
      const shape=element?.labelTarget||element;
      if(!shape||shape.waypoints||!shape.parent||shape===editor.get('canvas').getRootElement())return;
      touchShape=shape;shell.dataset.shapeDragging='true';
      if(matchMedia('(max-width:900px)').matches){document.querySelector('.bpmn-properties').classList.remove('is-open');byId('flow-properties-toggle').setAttribute('aria-expanded','false');}
      editor.get('selection').select(shape);
      editor.get('move').start(event,shape);
      if(dragging.context()?.prefix==='shape.move'){
        dragging.hover({element:shape.parent,gfx:registry.getGraphics(shape.parent)});
        event.preventDefault();event.stopImmediatePropagation();
      }else{touchShape=null;delete shell.dataset.shapeDragging;}
    },{capture:true,passive:false});
    // A short mouse drag can stay over the original graphic without entering
    // another target. Seed its expanded container as for touch; keep multi-select
    // and modifier gestures with the modeler's normal mouse handling.
    byId('bpmn-canvas').addEventListener('mousedown',event=>{
      if(!ready||busy||inputMode!=='select'||event.button!==0||event.shiftKey||event.ctrlKey||event.metaKey||dragging.context())return;
      if(editor.get('selection').get().length>1)return;
      const graphic=event.target.closest?.('.djs-element'),raw=graphic&&registry.get(graphic.dataset.elementId);
      const shape=raw?.labelTarget||raw;
      if(!shape||shape.waypoints||shape.parent?.type!=='bpmn:SubProcess')return;
      mouseShape=shape;shell.dataset.shapeDragging='true';
      editor.get('selection').select(shape);
      editor.get('move').start(event,shape);
      if(dragging.context()?.prefix==='shape.move'){
        dragging.hover({element:shape.parent,gfx:registry.getGraphics(shape.parent)});
        event.preventDefault();event.stopImmediatePropagation();
      }else{mouseShape=null;delete shell.dataset.shapeDragging;}
    },{capture:true});
    editor.on('shape.move.cleanup',event=>{
      if(!touchShape&&!mouseShape)return;
      const open=!!touchShape&&!event.context.delta,elementId=(touchShape||mouseShape).id;
      touchShape=mouseShape=null;delete shell.dataset.shapeDragging;
      if(open)byId('bpmn-canvas').dispatchEvent(new CustomEvent('bpmn-touch-picked',{detail:{elementId}}));
    });
    const items = kind => kind === 'PROCESS' ? config.processes : config.documents || [];
    const linkable = element => !!element && !element.waypoints && !element.labelTarget &&
      /^bpmn:.*(?:Task|Activity|Event|Gateway|SubProcess)$/.test(element.type);
    const title = (element, kind) => {
      const id = BpmnTools.linkIds(element)[kind];
      if (!id) return 'Kein Prozess verknüpft.';
      return items(kind).find(item => String(item.id) === id)?.title || 'Nicht mehr verfügbare Verknüpfung (ID ' + id + ')';
    };
    const sync = () => {
      const selected = getSelection(), allowed = ready && !busy && linkable(selected);
      byId('flow-process-pick').disabled=!allowed;byId('flow-document-pick').disabled=!allowed;
      byId('flow-process-current').textContent=selected?title(selected,'PROCESS'):'Element auswählen.';
      const list=byId('flow-document-current');list.replaceChildren();
      const ids=selected?BpmnTools.documentIds(selected):[];
      if(!ids.length)list.textContent=selected?'Kein Dokument verknüpft.':'Element auswählen.';
      for(const id of ids){
        const row=document.createElement('div'),name=document.createElement('span'),remove=document.createElement('button');
        const doc=items('DOCUMENT').find(item=>String(item.id)===id);
        name.textContent=(doc?.title||'Nicht verfügbar (ID '+id+')')+(doc?.available===false?' · Freigabe fehlt':'');
        remove.type='button';remove.className='secondary';remove.textContent='×';remove.setAttribute('aria-label','Dokument '+(doc?.title||id)+' entfernen');remove.disabled=!allowed;
        const element=selected;remove.addEventListener('click',()=>updateLink('DOCUMENT',BpmnTools.documentIds(element).filter(value=>value!==id),element));
        row.append(name,remove);list.append(row);
      }
      for (const button of shell.querySelectorAll('[data-flow-shape],#flow-connect,#flow-select,#flow-pan')) button.disabled = !ready || busy;
      byId('flow-delete').disabled=!ready||busy||!editor.get('selection').get().length;
      byId('flow-undo').disabled = !ready || busy || !stack.canUndo();
      byId('flow-redo').disabled = !ready || busy || !stack.canRedo();
    };
    byId('bpmn-canvas').addEventListener('bpmn-state', event => {({ready,busy} = event.detail);sync();});
    editor.on('selection.changed', sync);
    editor.on('commandStack.changed', sync);
    const close = () => {dialog.close();picker = null;byId('flow-upload-frame').removeAttribute('src');};
    const apply = id => {
      if (!picker || busy || !ready) return;
      const element = registry.get(picker.element.id);
      if (element !== picker.element || !linkable(element)) {
        close();status('Das Element ist nicht mehr vorhanden. Bitte erneut auswählen.', true);return;
      }
      editor.get('selection').select(element);updateLink(picker.kind, id, element);close();sync();
    };
    const render = () => {
      if (!picker) return;
      const term = byId('flow-link-query').value.trim().toLocaleLowerCase('de');
      const found = items(picker.kind).filter(item =>
        (item.title + ' ' + (item.level || '')).toLocaleLowerCase('de').includes(term) &&
        (picker.kind!=='DOCUMENT'||((!byId('flow-link-kind').value||item.document_type===byId('flow-link-kind').value)&&(!byId('flow-link-department').value||String(item.department_id)===byId('flow-link-department').value))));
      const list = byId('flow-link-results');list.replaceChildren();
      const current = BpmnTools.linkIds(picker.element)[picker.kind];
      byId('flow-link-count').textContent = found.length + ' Treffer · ' + Math.min(visible,found.length) + ' angezeigt'+(picker.kind==='DOCUMENT'?' · '+picker.pending.size+' ausgewählt':'');
      if (!found.length) {
        const note = document.createElement('p');note.textContent = 'Keine passenden Einträge gefunden.';list.append(note);
      }
      for (const item of found.slice(0,visible)) {
        const multiple=picker.kind==='DOCUMENT';
        const button = document.createElement(multiple?'label':'button');button.className = 'secondary flow-link-option';
        if(!multiple){button.type='button';button.setAttribute('aria-pressed',String(String(item.id) === current));}
        else{
          const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.checked=picker.pending.has(String(item.id));
          checkbox.addEventListener('change',()=>{if(checkbox.checked)picker.pending.add(String(item.id));else picker.pending.delete(String(item.id));byId('flow-link-count').textContent=found.length+' Treffer · '+picker.pending.size+' ausgewählt';});button.append(checkbox);
        }
        const name = document.createElement('strong');name.textContent = item.title;button.append(name);
        const hint = document.createElement('span');
        hint.textContent = picker.kind === 'DOCUMENT' ? (item.available===false?'Ohne aktive Freigabe · Veröffentlichung des Diagramms erst nach Freigabe möglich':'Aktuelle freigegebene Fassung') :
          (item.level || 'Prozess') + (item.available === false ? ' · Noch nicht als Lesefassung verfügbar' : '');
        button.append(hint);if(!multiple)button.addEventListener('click',() => apply(String(item.id)));list.append(button);
      }
      byId('flow-link-more').hidden = found.length <= visible;
    };
    const open = kind => {
      const element = getSelection();if (!ready || busy || !linkable(element)) return;
      picker = {kind,element,pending:new Set(BpmnTools.documentIds(element))};visible = 40;
      byId('flow-document-filters').hidden=kind!=='DOCUMENT';byId('flow-document-upload').hidden=kind!=='DOCUMENT';byId('flow-link-apply').hidden=kind!=='DOCUMENT';byId('flow-link-apply').disabled=false;
      byId('flow-upload-panel').hidden=true;byId('flow-link-search').hidden=false;
      byId('flow-link-picker-title').textContent = kind === 'PROCESS' ? 'Prozess auswählen' : 'Dokument auswählen';
      byId('flow-link-picker-step').textContent = 'Für: ' + (element.businessObject.name || 'Unbenannter Schritt');
      byId('flow-link-remove').disabled = kind==='DOCUMENT'?!picker.pending.size:!BpmnTools.linkIds(element)[kind];
      byId('flow-link-query').value = '';render();dialog.showModal();byId('flow-link-query').focus();
      if(kind==='DOCUMENT')refreshDocuments(picker).catch(error=>{if(dialog.open)byId('flow-link-count').textContent=error.message;});
    };
    byId('flow-process-pick').addEventListener('click',() => open('PROCESS'));
    byId('flow-document-pick').addEventListener('click',() => open('DOCUMENT'));
    byId('flow-link-query').addEventListener('input',() => {visible = 40;render();});
    byId('flow-link-more').addEventListener('click',() => {visible += 40;render();});
    byId('flow-link-picker-close').addEventListener('click',close);
    byId('flow-link-cancel').addEventListener('click',close);
    byId('flow-link-remove').addEventListener('click',() => apply(picker?.kind==='DOCUMENT'?[]:''));
    byId('flow-link-apply').addEventListener('click',()=>apply([...picker.pending]));
    dialog.addEventListener('close',() => {picker = null;byId('flow-upload-frame').removeAttribute('src');});
    const filters=()=>{
      for(const [id,key,label] of [['flow-link-kind','document_type','kind'],['flow-link-department','department_id','department']]){
        const select=byId(id),previous=select.value;select.replaceChildren(new Option(id==='flow-link-kind'?'Alle Dokumentenarten':'Alle Abteilungen',''));
        for(const [value,title] of [...new Map(items('DOCUMENT').map(item=>[String(item[key]),item[label]])).entries()].sort((a,b)=>a[1].localeCompare(b[1],'de')))select.add(new Option(title,value));
        select.value=previous;
      }
    };
    let documentRequest=0;
    const refreshDocuments=async active=>{
      const token=++documentRequest;
      const response=await fetch(config.documents_url,{credentials:'same-origin',cache:'no-store'});
      if(!response.ok)throw new Error('Dokumentauswahl konnte nicht aktualisiert werden. Gespeicherte Dokumente bleiben im DMS erhalten.');
      const data=await response.json();if(picker!==active||token!==documentRequest)return false;
      config.documents=data.documents;filters();render();sync();return true;
    };
    filters();
    for(const id of ['flow-link-kind','flow-link-department'])byId(id).addEventListener('change',()=>{visible=40;render();});
    byId('flow-document-upload').addEventListener('click',()=>{byId('flow-link-search').hidden=true;byId('flow-upload-panel').hidden=false;byId('flow-link-apply').disabled=true;byId('flow-upload-frame').src=config.upload_url;});
    byId('flow-upload-back').addEventListener('click',()=>{byId('flow-upload-panel').hidden=true;byId('flow-link-search').hidden=false;byId('flow-link-apply').disabled=false;byId('flow-upload-frame').removeAttribute('src');});
    window.addEventListener('message',async event=>{
      if(event.origin!==location.origin||event.source!==byId('flow-upload-frame').contentWindow||event.data?.type!=='ims-document-uploaded'||!picker||picker.kind!=='DOCUMENT')return;
      const active=picker;
      try{
        if(!await refreshDocuments(active))return;
        const id=String(event.data.id);if(!config.documents.some(doc=>String(doc.id)===id))throw new Error('Das gespeicherte Dokument ist in dieser Auswahl nicht verfügbar.');
        picker.pending.add(id);byId('flow-link-query').value='';byId('flow-link-kind').value='';byId('flow-link-department').value='';
        byId('flow-upload-back').click();visible=Math.max(40,config.documents.findIndex(doc=>String(doc.id)===id)+1);render();sync();
        status('Dokument im DMS gespeichert. Zuordnung mit Übernehmen bestätigen.');
      }catch(error){status(error.message,true);}
    });
    for (const button of shell.querySelectorAll('[data-flow-shape]')) {
      // Use the same native dragstart -> create service as the BPMN palette.
      // The modeler owns the preview, snapping, drop validation and undo command.
      button.draggable = true;
      button.title = 'Auf die Zeichenfläche ziehen oder anklicken und anschließend platzieren';
      button.addEventListener('mousedown',event => event.stopPropagation());
      const start = event => {
        if (!ready || busy) {event.preventDefault();return;}
        const shape = editor.get('elementFactory').createShape({type:button.dataset.flowShape});
        editor.get('create').start(event,shape);
        status('Auf der Zeichenfläche ablegen oder zum Platzieren klicken. Esc bricht ab.');
      };
      button.addEventListener('dragstart',event=>{if(inputMode==='pan')setMode('select');start(event);});
      button.addEventListener('click',event=>{if(inputMode==='pan')setMode('select');start(event);});
    }
    byId('flow-connect').addEventListener('click',() => {
      if (!ready || busy) return;
      if(inputMode==='pan')setMode('select');editor.get('globalConnect').toggle();status('Ausgangsschritt und anschließend Ziel anklicken. Esc bricht ab.');
    });
    byId('flow-delete').addEventListener('click',()=>{if(ready&&!busy)editor.get('modeling').removeElements(editor.get('selection').get().slice());});
    byId('flow-undo').addEventListener('click',() => {if (!busy && stack.canUndo()) stack.undo();});
    byId('flow-redo').addEventListener('click',() => {if (!busy && stack.canRedo()) stack.redo();});
    byId('flow-advanced').addEventListener('click',() => {
      const expanded = shell.classList.toggle('flow-advanced-tools');
      byId('flow-advanced').setAttribute('aria-pressed',String(expanded));
      byId('flow-advanced').textContent = expanded ? 'Grundformen' : 'Weitere Formen';
    });
    sync();
    return {sync};
  };
})();
