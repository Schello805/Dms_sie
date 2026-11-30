const assert=require('node:assert/strict');
const {linkIds,documentIds,description,issues,searchable}=require('../dms/static/dms/bpmn-tools.js');
const a={id:'a',type:'bpmn:Task',businessObject:{name:'Prüfung',documentation:[{text:'IMS-DOCUMENT-ID:42'}]}};
const b={id:'b',type:'bpmn:ExclusiveGateway',businessObject:{name:'Ergebnis'}};
const c={id:'c',type:'bpmn:EndEvent',businessObject:{name:'Ende'}};
const d={id:'d',type:'bpmn:Task',businessObject:{name:'Korrektur'}};
const edge=(id,source,target,name)=>({id,type:'bpmn:SequenceFlow',source,target,businessObject:{name}});
const links=[edge('ab',a,b),edge('bc',b,c,'Ja'),edge('bd',b,d)];
assert.deepEqual(linkIds(a),{DOCUMENT:'42'});
assert.equal(issues([a,b,c,d,...links],[],[{id:42}]).length,1);
assert.equal(issues([a,b,c,d,...links],[],[]).length,2);
assert(issues([a],[],[{id:42}]).some(i=>i.text.includes('Keine Ablaufverbindung')));
assert(searchable(a,[],[{id:42,title:'AA-0042 Endprüfung'}]).includes('aa-0042'));
assert(!searchable(a,[],[]).includes('endprüfung'));
console.log('BPMN links, authorization-aware search and structural hints passed.');

a.businessObject.documentation.push({text:'IMS-DOCUMENT-ID:43'},{text:'IMS-DOCUMENT-ID:42'},{text:'Arbeitsbeschreibung'});
assert.deepEqual(documentIds(a),['42','43']);
assert.equal(description(a),'Arbeitsbeschreibung');
assert(searchable(a,[],[{id:43,title:'AA-0043 Nacharbeit'}]).includes('nacharbeit'));
assert(issues([a],[],[{id:42},{id:43,available:false}]).some(item=>item.text.includes('43')));

const {verticalLayout}=require('../dms/static/dms/bpmn-tools.js');
for(const item of [a,b,c,d])Object.assign(item,{parent:{id:'process'},x:0,y:0,width:100,height:80});
const layout=verticalLayout([a,b,c,d,...links,edge('retry',d,a,'Erneut')]);
const at=id=>layout.find(item=>item.shape.id===id);
assert.equal(layout.length,4);
assert(at('a').y<at('b').y&&at('b').y<at('c').y&&at('b').y<at('d').y);
assert.equal(at('c').y,at('d').y);
assert.notEqual(at('c').x,at('d').x);
console.log('Vertical ordering preserves branches and terminates with rework cycles.');

const isolated={id:'isolated',type:'bpmn:Task',parent:{id:'process'},x:0,y:0,width:500,height:80};
const grouped=verticalLayout([isolated,a,b,c,d,...links]);
const lone=grouped.find(item=>item.shape===isolated);
for(const item of grouped.filter(item=>item.shape!==isolated))assert(item.x>=lone.x+isolated.width+60,'Disconnected stream overlaps connected flow');

const mapIssues=issues([a],[],[],{landscape:true});
assert(!mapIssues.some(item=>item.text.includes('Keine Ablaufverbindung')));
assert(mapIssues.some(item=>item.text.includes('Dokument')),'Landscape mode must retain document access checks');
