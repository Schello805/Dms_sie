from django.utils import timezone
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, transaction
from django.test import TestCase, SimpleTestCase
from . import tests as fixtures, services as s, processes, bpmn, process_demo, process_map


class BpmnTests(TestCase):
    setUp=fixtures.WorkflowTests.setUp
    enable_runtime_role=fixtures.WorkflowTests.enable_runtime_role

    def root(self,code='BPMN',publish=True):
        return processes.save(self.reviewer,None,None,code,dict(title='BPMN Prozess',description='Beschreibung',owner_id=s.actor(self.author)),publish,True,'')

    def test_process_page_reads_owner_once(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        self.enable_runtime_role()
        target = self.root()
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(f'/processes/{target}/bpmn/')
        self.assertEqual(response.status_code, 200)
        reads = [query['sql'] for query in captured
                 if ''.join(query['sql'].lower().split()).startswith('selectdisplay_namefromuserswhereid=')]
        self.assertEqual(len(reads), 1)

    def test_draft_release_read_access_and_runtime_guards(self):
        self.enable_runtime_role()
        process=self.root()
        version=bpmn.save(self.reviewer,process,bpmn.EMPTY,0,False)
        self.assertEqual(version,1)
        self.assertNotContains(self.client.get(f'/processes/{process}/bpmn/'),'StartEvent_IMS')
        changed=bpmn.EMPTY.replace('name="Start"','name="Freigegebener Start"')
        self.assertEqual(bpmn.save(self.reviewer,process,changed,1,True),2)
        self.assertContains(self.client.get(f'/processes/{process}/bpmn/'),'Freigegebener Start')
        bpmn.save(self.reviewer,process,bpmn.EMPTY,2,False)
        self.assertContains(self.client.get(f'/processes/{process}/bpmn/'),'Freigegebener Start')
        self.client.force_login(self.reader)
        page=self.client.get(f'/processes/{process}/bpmn/?edit=1')
        self.assertContains(page,'viewer.js');self.assertNotContains(page,'modeler.js')
        self.assertEqual(self.client.post(f'/processes/{process}/bpmn/',{},content_type='application/json').status_code,403)
        for user in (self.reader,self.author,self.approver):
            with self.assertRaises(PermissionDenied):bpmn.save(user,process,bpmn.EMPTY,3,True)
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,process,bpmn.EMPTY,1,True)
        with self.assertRaises(DatabaseError),transaction.atomic():s.query('DELETE FROM process_bpmn_revisions')
        with self.assertRaises(DatabaseError),transaction.atomic():s.query("UPDATE process_bpmn SET live_xml='bad'")
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn_revisions')),1)

    def test_hidden_and_unpublished_processes(self):
        parent=self.root(publish=False)
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,parent,bpmn.EMPTY,0,True)
        self.assertFalse(s.query('SELECT * FROM process_bpmn'))
        bpmn.save(self.reviewer,parent,bpmn.EMPTY,0,False)
        self.assertEqual(self.client.get(f'/processes/{parent}/bpmn/').status_code,404)
        processes.save(self.reviewer,parent,None,'BPMN',dict(title='Parent',description='Ready',owner_id=s.actor(self.author)),True,True,'')
        bpmn.save(self.reviewer,parent,bpmn.EMPTY,1,True)
        processes.save(self.reviewer,parent,None,'BPMN',dict(title='Parent',description='Ready',owner_id=s.actor(self.author)),False,False,'')
        self.assertEqual(self.client.get(f'/processes/{parent}/bpmn/').status_code,404)
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,parent,bpmn.EMPTY,2,False)

    def test_safe_xml_and_form_errors(self):
        for xml in ['<bad/>','<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><foo>&xxe;</foo>',bpmn.EMPTY.replace('<bpmn:startEvent','<bpmn:scriptTask').replace('/></bpmn:process>','><bpmn:script>alert(1)</bpmn:script></bpmn:scriptTask></bpmn:process>'),bpmn.EMPTY.replace('name="Start"','name="Start" onload="alert(1)"'),'x'*(bpmn.MAX_BYTES+1)]:
            with self.assertRaises(ValidationError):bpmn.validate_xml(xml)
        self.assertEqual(bpmn.validate_xml(bpmn.EMPTY),bpmn.EMPTY)
        process=self.root();self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get(f'/processes/{process}/bpmn/?edit=1').status_code,200)
        self.assertEqual(self.client.post(f'/processes/{process}/bpmn/',{'xml':bpmn.EMPTY,'expected':0,'publish':True},content_type='application/json').status_code,200)
        self.assertEqual(self.client.post(f'/processes/{process}/bpmn/',{'xml':bpmn.EMPTY,'expected':0,'publish':True},content_type='application/json').status_code,409)
        self.assertEqual(self.client.post(f'/processes/{process}/bpmn/',[],content_type='application/json').status_code,409)
        self.assertEqual(self.client.get('/assets/bpmn/18.31.0/modeler.js').status_code,200)
        self.assertEqual(self.client.get('/assets/bpmn/18.31.0/missing.js').status_code,404)

    def test_document_links_use_current_release_and_enforce_access(self):
        fixtures.WorkflowTests.publish(self)
        document=s.get_version(self.author,self.vid)[1]['document_id']
        s.query('SELECT set_document_login_required(%s,%s,true,%s)',[s.actor(self.reviewer),document,''])
        root=self.root()
        xml=bpmn.EMPTY.replace('<bpmn:startEvent id="StartEvent_IMS" name="Start"/>',f'<bpmn:startEvent id="StartEvent_IMS" name="Start"><bpmn:documentation>IMS-DOCUMENT-ID:{document}</bpmn:documentation></bpmn:startEvent>')
        bpmn.save(self.reviewer,root,xml,0,True)
        guest=self.client.get(f'/processes/{root}/')
        self.assertEqual(guest.context['config']['documents'],[])
        self.assertNotContains(guest,'Testdokument')
        self.client.force_login(self.reader)
        reader=self.client.get(f'/processes/{root}/')
        self.assertEqual(reader.context['config']['documents'][0]['id'],document)
        self.assertTrue(reader.context['config']['documents'][0]['url'].startswith('/d/'))
        self.client.force_login(self.reviewer)
        edit=self.client.get(f'/processes/{root}/bpmn/?edit=1')
        self.assertContains(edit,'id="flow-document-pick"')
        self.assertContains(edit,'id="flow-link-picker"')
        self.assertNotContains(reader,'id="flow-link-picker"')
        self.assertEqual(edit.context['config']['documents'][0]['id'],document)

    def test_process_start_is_a_diagram_without_cards(self):
        root=self.root()
        response=self.client.get('/processes/')
        self.assertContains(response,'id="bpmn-canvas"')
        self.assertNotContains(response,'process-tile')
        self.assertNotContains(response,'process-grid')
        self.assertIn('IMS-PROCESS-ID:'+str(root),response.context['config']['xml'])
        self.assertIn('/processes/'+str(root)+'/',[p['url'] for p in response.context['config']['processes']])

    def test_step_info_and_embedded_preview_keep_access_boundaries(self):
        process=self.root()
        draft=self.root('DRAFT-INFO',False)
        self.assertEqual(self.client.get(f'/processes/{draft}/step-info/').status_code,404)
        self.assertEqual(self.client.get(f'/processes/{process}/step-info/').json()['description'],'Beschreibung')
        fixtures.WorkflowTests.publish(self)
        document=s.get_version(self.author,self.vid)[1]['document_id']
        s.query('SELECT set_document_login_required(%s,%s,true,%s)',[s.actor(self.reviewer),document,''])
        self.assertEqual(self.client.get(f'/process-documents/{document}/preview/').status_code,403)
        self.client.force_login(self.reader)
        response=self.client.get(f'/process-documents/{document}/preview/')
        self.assertEqual(response.status_code,302)
        self.assertIn('embedded=1',response.url)
        preview=self.client.get(response.url)
        self.assertEqual(preview.status_code,200)
        self.assertEqual(preview.headers['X-Frame-Options'],'SAMEORIGIN')
        self.assertNotContains(preview,'Anwendungsinformationen')
        self.assertEqual(self.client.get(f'/processes/{draft}/step-info/').status_code,404)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get(f'/processes/{draft}/step-info/').status_code,200)

    def test_invalid_imported_document_identifiers_do_not_break_reader(self):
        process=self.root()
        xml=bpmn.EMPTY.replace('<bpmn:startEvent id="StartEvent_IMS" name="Start"/>','<bpmn:startEvent id="StartEvent_IMS" name="Start"><bpmn:documentation>IMS-DOCUMENT-ID:999999999999999999999999999</bpmn:documentation></bpmn:startEvent>')
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,process,xml,0,True)
        bpmn.save(self.reviewer,process,xml,0,False)
        self.client.force_login(self.reviewer)
        response=self.client.get(f'/processes/{process}/?edit=1')
        self.assertEqual(response.status_code,200)
        self.assertFalse(any(str(doc['id'])=='999999999999999999999999999' for doc in response.context['config']['documents']))

    def test_large_text_uses_download_instead_of_unsupported_preview(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from . import storage
        from .previews import MAX_TEXT_PREVIEW_BYTES
        for file in s.query('SELECT file_id FROM version_files WHERE version_id=%s',[self.vid]):
            s.remove_file(self.author,self.vid,file['file_id'],'')
        storage.upload(self.author,self.vid,SimpleUploadedFile('large.txt',b'x'*(MAX_TEXT_PREVIEW_BYTES+1)))
        fixtures.WorkflowTests.publish(self)
        document=s.get_version(self.author,self.vid)[1]['document_id']
        process=self.root()
        self.client.force_login(self.reviewer)
        page=self.client.get(f'/processes/{process}/bpmn/?edit=1')
        choice=next(d for d in page.context['config']['documents'] if d['id']==document)
        self.assertIsNone(choice['preview_url'])
        self.client.logout()
        self.assertEqual(self.client.get(f'/process-documents/{document}/preview/').status_code,409)
        response=self.client.get(choice['url'])
        self.assertEqual(response.status_code,302)
        self.assertNotIn('/viewer/',response.url)

    def test_document_publication_gate_is_atomic_and_runtime_enforced(self):
        self.enable_runtime_role()
        process=self.root()
        document=s.get_version(self.author,self.vid)[1]['document_id']
        xml=bpmn.EMPTY.replace('name="Start"/>',f'name="Start"><bpmn:documentation>IMS-DOCUMENT-ID:{document}</bpmn:documentation></bpmn:startEvent>')
        self.assertEqual(bpmn.save(self.reviewer,process,xml,0,False),1)
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,process,xml,1,True)
        self.client.force_login(self.reviewer)
        response=self.client.post(f'/processes/{process}/bpmn/',{'xml':xml,'expected':1,'publish':True},content_type='application/json')
        self.assertEqual(response.status_code,409)
        self.assertIn('freigegebene Fassung',response.json()['error'])
        with self.assertRaises(DatabaseError),transaction.atomic():
            s.query('SELECT save_process_bpmn(%s,%s,%s,1,true,%s)',[s.actor(self.reviewer),process,xml,''])
        self.assertEqual(s.query('SELECT edit_version FROM process_bpmn WHERE process_id=%s',[process])[0]['edit_version'],1)
        self.assertEqual(s.query('SELECT * FROM process_bpmn_revisions WHERE process_id=%s',[process]),[])
        fixtures.WorkflowTests.publish(self)
        self.assertEqual(bpmn.save(self.reviewer,process,xml,1,True),2)
        mixed=xml.replace('</bpmn:startEvent>','<bpmn:documentation>IMS-DOCUMENT-ID:999999</bpmn:documentation></bpmn:startEvent>')
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,process,mixed,2,True)
        s.new_revision(self.author,self.vid,reason='Neue Fassung in Arbeit')
        self.assertEqual(bpmn.save(self.reviewer,process,xml,2,True),3)
        s.query('SELECT set_document_active(%s,%s,false)',[s.actor(self.reviewer),document])
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,process,xml,3,True)

    def test_draft_choices_are_qmb_only_and_all_document_ids_are_resolved(self):
        process=self.root()
        first=s.get_version(self.author,self.vid)[1]['document_id']
        self.client.force_login(self.reviewer)
        response=self.client.get(f'/processes/{process}/bpmn/documents/')
        self.assertEqual(response.status_code,200)
        choice=next(doc for doc in response.json()['documents'] if doc['id']==first)
        self.assertFalse(choice['available'])
        for user in (self.author,self.reader,self.approver):
            self.client.force_login(user)
            self.assertEqual(self.client.get(f'/processes/{process}/bpmn/documents/').status_code,403)
        fixtures.WorkflowTests.publish(self)
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .simple_workflow import upload_document
        second_version=upload_document(self.reviewer,dict(number='BPMN-SECOND',title='Zweite Anlage',document_type='Richtlinie',department=self.dep,change_summary='',effective_from=timezone.now()),SimpleUploadedFile('two.txt',b'Zweite Anlage'),True)
        second=s.get_version(self.reviewer,second_version)[1]['document_id']
        xml=bpmn.EMPTY.replace('name="Start"/>',f'name="Start"><bpmn:documentation>IMS-DOCUMENT-ID:{first}</bpmn:documentation><bpmn:documentation>IMS-DOCUMENT-ID:{second}</bpmn:documentation></bpmn:startEvent>')
        bpmn.save(self.reviewer,process,xml,0,True)
        self.client.logout()
        response=self.client.get(f'/processes/{process}/')
        self.assertEqual({doc['id'] for doc in response.context['config']['documents']},{first,second})

    def test_embedded_upload_uses_regular_workflow_and_same_origin_frames(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.force_login(self.reviewer)
        response=self.client.get('/new/?process_upload=1')
        self.assertEqual(response['X-Frame-Options'],'SAMEORIGIN')
        response=self.client.post('/new/?process_upload=1',dict(number='BPMN-UPLOAD',title='Anlage aus Prozess',document_type='Richtlinie',department=self.dep,classification='INTERNAL',intent='submit',file=SimpleUploadedFile('upload.txt',b'DMS Anlage')))
        self.assertEqual(response.status_code,200)
        document=response.context['uploaded_document']['id']
        self.assertIsNotNone(s.query('SELECT current_release(%s) AS id',[document])[0]['id'])
        self.assertContains(response,'process-upload-result')
        self.assertNotContains(response,'window.top.location')

    def test_embedded_author_upload_does_not_bypass_qmb_approval(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.force_login(self.author)
        response=self.client.post('/new/?process_upload=1',dict(number='AUTHOR-PROCESS-UPLOAD',title='Autorenentwurf',document_type='Richtlinie',department=self.dep,classification='INTERNAL',intent='draft',file=SimpleUploadedFile('draft.txt',b'Entwurf')))
        self.assertEqual(response.status_code,200)
        document=response.context['uploaded_document']['id']
        self.assertIsNone(s.query('SELECT current_release(%s) AS id',[document])[0]['id'])
        self.assertEqual(s.query('SELECT status FROM document_versions WHERE document_id=%s',[document])[0]['status'],'DRAFT')

    def test_publication_takes_document_lifecycle_share_lock(self):
        fixtures.WorkflowTests.publish(self)
        process=self.root()
        document=s.get_version(self.author,self.vid)[1]['document_id']
        xml=bpmn.EMPTY.replace('name="Start"/>',f'name="Start"><bpmn:documentation>IMS-DOCUMENT-ID:{document}</bpmn:documentation></bpmn:startEvent>')
        query="SELECT 1 FROM pg_locks WHERE locktype='advisory' AND pid=pg_backend_pid() AND classid=0 AND objid=%s AND objsubid=1 AND mode='ShareLock' AND granted"
        self.assertEqual(s.query(query,[document]),[])
        self.assertEqual(bpmn.save(self.reviewer,process,xml,0,True),1)
        self.assertTrue(s.query(query,[document]))

    def test_landscape_is_editable_versioned_and_access_controlled(self):
        self.enable_runtime_role()
        process=self.root()
        self.client.force_login(self.reviewer)
        page=self.client.get('/processes/?edit=1')
        self.assertTrue(page.context['config']['edit'])
        self.assertContains(page,'data-flow-shape="bpmn:ExclusiveGateway"')
        xml=page.context['config']['xml']
        self.assertIn('IMS-PROCESS-ID:'+str(process),xml)
        response=self.client.post('/processes/',{'xml':xml,'expected':0,'publish':False},content_type='application/json')
        self.assertEqual(response.status_code,200)
        changed=xml.replace('BPMN Prozess','Eigene Position')
        self.assertEqual(bpmn.save(self.reviewer,None,changed,1,True),2)
        self.client.logout()
        self.assertContains(self.client.get('/processes/'),'Eigene Position')
        self.assertNotContains(self.client.get('/processes/?edit=1'),'modeler.js')
        self.assertEqual(self.client.get('/processes/bpmn/documents/').status_code,403)
        for user in (self.reader,self.author,self.approver):
            with self.assertRaises(PermissionDenied):bpmn.save(user,None,xml,2,True)
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,None,xml,1,True)
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')),1)
        with self.assertRaises(DatabaseError),transaction.atomic():s.query('DELETE FROM process_bpmn_revisions WHERE process_id IS NULL')
        processes.save(self.reviewer,process,None,'BPMN',dict(title='BPMN Prozess',description='Beschreibung',owner_id=s.actor(self.author)),False,False,'')
        self.assertNotContains(self.client.get('/processes/'),'Eigene Position')

    def test_landscape_publication_requires_released_documents(self):
        self.enable_runtime_role()
        document=s.get_version(self.author,self.vid)[1]['document_id']
        xml=bpmn.EMPTY.replace('name="Start"/>',f'name="Start"><bpmn:documentation>IMS-DOCUMENT-ID:{document}</bpmn:documentation></bpmn:startEvent>')
        bpmn.save(self.reviewer,None,xml,0,False)
        with self.assertRaises(ValidationError):bpmn.save(self.reviewer,None,xml,1,True)
        self.assertEqual(s.query('SELECT live_xml FROM process_bpmn WHERE process_id IS NULL')[0]['live_xml'],None)

    def test_company_hierarchy_is_connected_deep_and_non_destructive(self):
        from . import company_processes
        from xml.etree import ElementTree as ET
        self.enable_runtime_role()
        process_demo.install(self.reviewer)
        original=s.query('SELECT process_id,draft_xml,live_xml FROM process_bpmn ORDER BY process_id')
        company=company_processes.ensure(self.reviewer)
        nodes=processes.nodes(True)
        codes={node['code']:node for node in nodes}
        self.assertEqual(codes['DEMO-SIE-REVENUE']['parent_id'],company)
        for key in ('VENDING','RVM'):
            prefix='DEMO-SIE-'+key
            self.assertEqual(codes[prefix]['parent_id'],codes['DEMO-SIE-REVENUE']['id'])
            self.assertEqual(codes[prefix+'-PRODUCTION']['parent_id'],codes[prefix]['id'])
            self.assertEqual(codes[prefix+'-PURCHASING']['parent_id'],codes[prefix+'-PRODUCTION']['id'])
            self.assertEqual(codes[prefix+'-ASSEMBLY']['level'],6)
        self.assertEqual(company_processes.ensure(self.reviewer),company)
        self.assertEqual(s.query('SELECT process_id,draft_xml,live_xml FROM process_bpmn WHERE process_id=ANY(%s::bigint[]) ORDER BY process_id',[[item['process_id'] for item in original]]),original)
        page=self.client.get('/processes/')
        xml=page.context['config']['xml'];root=ET.fromstring(xml)
        self.assertEqual(len(root.findall('.//{'+bpmn.BPMN+'}callActivity')),5)
        self.assertEqual(len(root.findall('.//{'+bpmn.BPMN+'}association')),4)
        for title in ('Betrieb der Firma','Generieren von Umsatz','Verkauf von Vending-Automaten','Verkauf von RVM-Automaten','Service'):self.assertIn(title,xml)
        selected=codes['DEMO-SIE-RVM']
        projected=ET.fromstring(process_map.visible_xml(xml,{node['id'] for node in nodes if node['id']!=selected['id']}))
        self.assertFalse(any(edge.get('targetRef')=='Process_'+str(selected['id']) for edge in projected.findall('.//{'+bpmn.BPMN+'}association')))
        bpmn.save(self.reviewer,None,bpmn.EMPTY,0,True)
        self.client.force_login(self.reviewer)
        response=self.client.post('/processes/demo/',{'action':'company'})
        self.assertRedirects(response,'/processes/?edit=1&structure=company')
        self.assertEqual(s.query('SELECT live_xml FROM process_bpmn WHERE process_id IS NULL')[0]['live_xml'],bpmn.EMPTY)
        opened=self.client.get('/processes/?edit=1&structure=company')
        self.assertTrue(opened.context['config']['initialDirty'])
        self.assertIn('Betrieb der Firma',opened.context['config']['xml'])
        self.assertEqual(self.client.get('/processes/').context['config']['xml'],process_map.visible_xml(bpmn.EMPTY,{node['id'] for node in processes.nodes(True)}))
        process_demo.toggle(self.reviewer,False)
        self.client.logout()
        self.assertEqual(self.client.get(f'/processes/{company}/').status_code,404)
        for user in (self.reader,self.author,self.approver):
            with self.assertRaises(PermissionDenied):company_processes.ensure(user)

    def test_structure_switch_retains_automatic_reader_and_unsaved_draft(self):
        from . import company_processes
        self.enable_runtime_role()
        process_demo.install(self.reviewer)
        previous=self.client.get('/processes/').context['config']['xml']
        draft=bpmn.EMPTY.replace('name="Start"','name="Mein bisheriger Arbeitsstand"')
        bpmn.save(self.reviewer,None,draft,0,False)
        company_processes.open_structure(self.reviewer)
        model=s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0]
        self.assertEqual(model['draft_xml'],draft)
        self.assertEqual(model['live_xml'],previous)
        self.assertNotIn('Betrieb der Firma',self.client.get('/processes/').context['config']['xml'])
        self.client.force_login(self.reviewer)
        loaded=self.client.get('/processes/?edit=1&structure=company')
        self.assertIn('Betrieb der Firma',loaded.context['config']['xml'])
        self.assertEqual(loaded.context['config']['expected'],model['edit_version'])

    def test_step_document_section_and_authorized_process_documents(self):
        self.enable_runtime_role()
        process=self.root('PROCESS-DOCS')
        document=s.get_version(self.author,self.vid)[1]['document_id']
        data=dict(title='Prozess mit Arbeitsanweisung',description='Beschreibung',owner_id=s.actor(self.author),documents=[document])
        processes.save(self.reviewer,process,None,'PROCESS-DOCS',data,True,True,'')
        self.assertEqual(self.client.get(f'/processes/{process}/step-info/').json()['documents'],[])
        fixtures.WorkflowTests.publish(self)
        docs=self.client.get(f'/processes/{process}/step-info/').json()['documents']
        self.assertEqual([item['id'] for item in docs],[document])
        self.assertTrue(docs[0]['url'].startswith('/d/'))
        page=self.client.get(f'/processes/{process}/bpmn/')
        self.assertContains(page,'Dokumente / Arbeitsanweisungen')
        self.assertFalse(page.context['config']['canEdit'])
        self.client.force_login(self.reviewer)
        self.assertTrue(self.client.get(f'/processes/{process}/bpmn/').context['config']['canEdit'])
        s.query('SELECT set_document_active(%s,%s,false)',[s.actor(self.reviewer),document])
        self.client.logout()
        self.assertEqual(self.client.get(f'/processes/{process}/step-info/').json()['documents'],[])

    def test_subprocess_input_links_published_parent_without_diagram(self):
        self.enable_runtime_role()
        parent = self.root('PARENT-INPUT')
        data = dict(title='Unterprozess', description='Beschreibung', owner_id=s.actor(self.author), inputs='Eigener Input')
        child = processes.save(self.reviewer, None, parent, 'CHILD-INPUT', data, True, True, '')
        info = self.client.get(f'/processes/{child}/step-info/').json()
        self.assertEqual(info['parent']['id'], parent)
        self.assertEqual(info['inputs'], 'Eigener Input')
        self.assertEqual(info['previous'], [])
        page = self.client.get(f'/processes/{child}/')
        self.assertContains(page, 'Übergeordneter Prozess')
        self.assertContains(page, info['parent']['url'])
        self.assertIsNone(self.client.get(f'/processes/{parent}/step-info/').json()['parent'])
        processes.save(self.reviewer, parent, None, 'PARENT-INPUT',
                       dict(title='Privater Elternentwurf', description='Entwurf', owner_id=s.actor(self.author)), False, True, '')
        self.assertEqual(self.client.get(f'/processes/{child}/step-info/').json()['parent']['title'], 'BPMN Prozess')
        self.client.force_login(self.reviewer)
        processes.save(self.reviewer, parent, None, 'PARENT-INPUT',
                       dict(title='Verborgen', description='Beschreibung', owner_id=s.actor(self.author)), False, False, '')
        self.assertIsNone(self.client.get(f'/processes/{child}/step-info/').json()['parent'])
        self.client.logout()
        self.assertEqual(self.client.get(f'/processes/{child}/step-info/').status_code, 404)

    def test_turtle_handoffs_use_published_diagrams_and_metadata(self):
        from . import process_turtle,demo_diagrams
        self.enable_runtime_role()
        def make(code,title,**extra):
            data=dict(title=title,description='Beschreibung',owner_id=s.actor(self.author),inputs='',outputs='',resources='',methods='',criteria='')
            data.update(extra)
            return processes.save(self.reviewer,None,None,code,data,True,True,'')
        before=make('TURTLE-A','Auftrag klären',outputs='Geklärter Auftrag')
        target=make('TURTLE-B','Produzieren',inputs='Auftrag und Material',outputs='Freigegebenes Gerät',resources='Montageplatz',methods='Arbeitsanweisung',criteria='Prüfung bestanden')
        after=make('TURTLE-C','Ausliefern',inputs='Freigegebenes Gerät und Lieferadresse')
        container=make('TURTLE-FLOW','Umsatzablauf')
        xml=demo_diagrams.build(dict(title='Umsatzablauf',code='TURTLE-FLOW'),[dict(id=before,title='Auftrag klären'),dict(id=target,title='Produzieren'),dict(id=after,title='Ausliefern')])
        bpmn.save(self.reviewer,container,xml,0,True)
        response=self.client.get(f'/processes/{target}/step-info/')
        self.assertEqual(response.status_code,200)
        info=response.json()
        self.assertEqual(info['inputs'],'Auftrag und Material')
        self.assertEqual(info['resources'],'Montageplatz')
        self.assertEqual(info['previous'][0]['outputs'],'Geklärter Auftrag')
        self.assertEqual(info['following'][0]['inputs'],'Freigegebenes Gerät und Lieferadresse')
        page=self.client.get(f'/processes/{target}/?turtle=1')
        self.assertTrue(page.context['config']['showTurtle'])
        self.assertContains(page,'Prüfung bestanden')
        self.assertContains(page,'id="flow-handoff-input"')
        self.assertContains(page,'id="flow-handoff-output"')
        self.assertContains(page,'Geklärter Auftrag')
        self.assertContains(page,'Freigegebenes Gerät und Lieferadresse')
        self.assertNotContains(page,'Turtle-Angaben bearbeiten')
        draft=dict(title='Vertraulicher Arbeitsstand',description='Entwurf',owner_id=s.actor(self.author),outputs='NICHT FREIGEGEBEN')
        processes.save(self.reviewer,before,None,'TURTLE-A',draft,False,True,'')
        bpmn.save(self.reviewer,container,bpmn.EMPTY,1,False)
        self.assertEqual(self.client.get(f'/processes/{target}/step-info/').json()['previous'][0]['outputs'],'Geklärter Auftrag')
        processes.save(self.reviewer,before,None,'TURTLE-A',draft,False,False,'')
        self.assertEqual(self.client.get(f'/processes/{target}/step-info/').json()['previous'],[])
        self.client.force_login(self.reviewer)
        self.assertContains(self.client.get(f'/processes/{target}/?turtle=1'),'Turtle-Angaben bearbeiten')
        self.assertContains(self.client.get(f'/processes/{target}/edit/'),'name="criteria"')



class TurtleGraphTests(SimpleTestCase):
    def test_gateways_cycles_hidden_steps_and_hierarchy_are_distinguished(self):
        from .process_turtle import neighbours
        def xml(middle='exclusiveGateway',association=False):
            return f'''<definitions xmlns="{bpmn.BPMN}"><process>
            <task id="A"><documentation>IMS-PROCESS-ID:1</documentation></task>
            <{middle} id="G"/><task id="B"><documentation>IMS-PROCESS-ID:2</documentation></task>
            <sequenceFlow sourceRef="G" targetRef="G"/>
            <{'association' if association else 'sequenceFlow'} sourceRef="A" targetRef="G"/>
            <sequenceFlow sourceRef="G" targetRef="B"/></process></definitions>'''
        self.assertEqual(neighbours(xml(),2,{1,2}),({1},set()))
        self.assertEqual(neighbours(xml(),1,{1,2}),(set(),{2}))
        self.assertEqual(neighbours(xml(),2,{2}),(set(),set()))
        self.assertEqual(neighbours(xml(middle='task'),2,{1,2}),(set(),set()))
        self.assertEqual(neighbours(xml(association=True),2,{1,2}),(set(),set()))
        self.assertEqual(neighbours('<bad>',2,{1,2}),(set(),set()))
