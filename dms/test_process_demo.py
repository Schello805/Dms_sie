import json
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from . import tests as fixtures, services as s, processes, process_demo, demo_diagrams, bpmn


class ProcessDemoTests(TestCase):
    setUp=fixtures.WorkflowTests.setUp
    enable_runtime_role=fixtures.WorkflowTests.enable_runtime_role

    def test_demo_is_optional_idempotent_and_hides_whole_tree(self):
        self.enable_runtime_role()
        own=processes.save(self.reviewer,None,None,'REAL',dict(title='Eigener Prozess',description='Echter Inhalt',owner_id=s.actor(self.author)),True,True,'')
        self.assertFalse(process_demo.state()['installed'])
        process_demo.install(self.reviewer)
        rows=s.query('SELECT * FROM ims_processes WHERE demo')
        self.assertEqual(len(rows),162)
        self.assertEqual({row['level'] for row in rows},{1,2,3,4})
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn WHERE live_xml IS NOT NULL')),162)
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn_revisions')),162)
        self.assertEqual(len(s.query('SELECT * FROM process_controls')),2)
        self.assertIn('Automaten fertigen und prüfen',self.client.get('/processes/').context['config']['xml'])
        leaf=next(row for row in rows if row['level']==4)
        self.assertContains(self.client.get(f'/processes/{leaf["id"]}/'),'DEMO')
        process_demo.install(self.reviewer)
        self.assertEqual(len(s.query('SELECT * FROM ims_processes WHERE demo')),162)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.post('/processes/demo/',{'action':'hide'}).status_code,302)
        self.assertNotContains(self.client.get('/processes/'),'Automaten fertigen und prüfen')
        self.client.logout()
        self.assertEqual(self.client.get(f'/processes/{leaf["id"]}/').status_code,404)
        self.assertEqual(self.client.get(f'/processes/{own}/').status_code,200)
        process_demo.toggle(self.reviewer,True)
        self.assertEqual(self.client.get(f'/processes/{leaf["id"]}/').status_code,200)
        self.assertEqual(len(s.query('SELECT * FROM ims_processes WHERE demo')),162)

    def test_only_qmb_can_install_or_toggle_and_post_required(self):
        for user in (self.reader,self.author,self.approver):
            with self.assertRaises(PermissionDenied):process_demo.install(user)
            with self.assertRaises(PermissionDenied):process_demo.toggle(user,True)
            self.client.force_login(user)
            self.assertEqual(self.client.post('/processes/demo/',{'action':'install'}).status_code,403)
            self.assertEqual(self.client.post('/processes/demo/',{'action':'extend'}).status_code,403)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get('/processes/demo/').status_code,405)

    def test_existing_diagrams_and_drafts_are_preserved_when_filling_gaps(self):
        self.enable_runtime_role()
        process_demo.install(self.reviewer)
        rows=s.query('SELECT * FROM ims_processes WHERE demo ORDER BY id')
        root=rows[0]
        version=s.query('SELECT edit_version FROM process_bpmn WHERE process_id=%s',[root['id']])[0]['edit_version']
        custom=bpmn.EMPTY.replace('name="Start"','name="Eigener Arbeitsstand"')
        bpmn.save(self.reviewer,root['id'],custom,version,False)
        self.assertEqual(demo_diagrams.ensure(self.reviewer),0)
        self.assertEqual(s.query('SELECT draft_xml FROM process_bpmn WHERE process_id=%s',[root['id']])[0]['draft_xml'],custom)
        # A real process must never receive an automatically generated diagram.
        real=processes.save(self.reviewer,None,None,'NON-DEMO',dict(title='Eigener Prozess',description='Real',owner_id=s.actor(self.author)),True,True,'')
        self.assertEqual(demo_diagrams.ensure(self.reviewer),0)
        self.assertFalse(s.query('SELECT 1 FROM process_bpmn WHERE process_id=%s',[real]))
        leaf=next(row for row in rows if row['level']==4)
        xml=s.query('SELECT live_xml FROM process_bpmn WHERE process_id=%s',[leaf['id']])[0]['live_xml']
        bpmn.validate_xml(xml)
        self.assertIn('exclusiveGateway',xml)
        self.assertIn('Flow_Retry',xml)
        self.assertIn('Abweichung klären',xml)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.post('/processes/demo/',{'action':'diagrams'}).status_code,302)
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn')),162)

    def test_upgrade_fills_only_missing_models(self):
        from unittest.mock import patch
        with patch('dms.process_demo.demo_diagrams.ensure'):
            process_demo.install(self.reviewer)
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn')),0)
        self.assertEqual(demo_diagrams.ensure(self.reviewer),162)
        self.assertEqual(demo_diagrams.ensure(self.reviewer),0)

    def test_demo_diagram_drilldown_and_hidden_urls(self):
        process_demo.install(self.reviewer)
        rows=s.query('SELECT * FROM ims_processes WHERE demo ORDER BY code')
        root=rows[0]
        page=self.client.get('/processes/')
        self.assertContains(page,f'/processes/{root["id"]}/')
        for level in range(1,5):
            node=next(row for row in rows if row['level']==level)
            response=self.client.get(f'/processes/{node["id"]}/bpmn/')
            self.assertEqual(response.status_code,200)
            self.assertEqual(len(response.context['crumbs']),level)
            self.assertIn('Flow_',response.context['config']['xml'])
            if level<4:
                target=next(row for row in rows if row['parent_id']==node['id'])
                self.assertIn('IMS-PROCESS-ID:'+str(target['id']),response.context['config']['xml'])
        process_demo.toggle(self.reviewer,False)
        self.assertEqual(self.client.get(f'/processes/{root["id"]}/bpmn/').status_code,404)

    def test_industrial_extension_preserves_old_data_hidden_state_and_deactivation(self):
        from unittest.mock import patch
        self.enable_runtime_role()
        with patch.object(process_demo,'BRANCHES',process_demo.BRANCHES[:8]):
            self.assertEqual(process_demo.install(self.reviewer),72)
        self.assertFalse(process_demo.state()['industrial'])
        self.assertEqual(self.client.get('/processes/').context['config']['xml'].count('<bpmn:sequenceFlow '),5)
        root=s.query("SELECT * FROM ims_processes WHERE code='DEMO-SIE-01'")[0]
        custom=dict(json.loads(root['draft']),title='Individuell bearbeiteter Vertrieb')
        processes.save(self.reviewer,root['id'],None,root['code'],custom,False,True,'')
        version=s.query('SELECT edit_version FROM process_bpmn WHERE process_id=%s',[root['id']])[0]['edit_version']
        bpmn.save(self.reviewer,root['id'],bpmn.EMPTY.replace('name="Start"','name="Eigener Entwurf"'),version,False)
        support=s.query("SELECT * FROM ims_processes WHERE code='DEMO-SIE-08'")[0]
        processes.save(self.reviewer,support['id'],None,support['code'],json.loads(support['draft']),False,False,'')
        process_demo.toggle(self.reviewer,False)
        before=s.query('SELECT * FROM ims_processes ORDER BY id')
        models=s.query('SELECT * FROM process_bpmn ORDER BY process_id')
        self.assertEqual(process_demo.install(self.reviewer,show=False),90)
        self.assertFalse(process_demo.state()['visible'])
        self.assertEqual(s.query('SELECT * FROM ims_processes WHERE id=ANY(%s::bigint[]) ORDER BY id',[[row['id'] for row in before]]),before)
        self.assertEqual(s.query('SELECT * FROM process_bpmn WHERE process_id=ANY(%s::bigint[]) ORDER BY process_id',[[row['process_id'] for row in models]]),models)
        self.assertEqual(process_demo.install(self.reviewer,show=False),0)
        self.assertEqual(len(s.query('SELECT * FROM process_controls')),2)
        self.assertEqual(len(s.query('SELECT * FROM ims_processes WHERE demo')),162)
        self.assertEqual(len(s.query('SELECT * FROM process_bpmn WHERE live_xml IS NOT NULL')),162)
        self.client.force_login(self.reviewer)
        response=self.client.post('/processes/demo/',{'action':'extend'})
        self.assertEqual(response.status_code,302)
        self.assertFalse(process_demo.state()['visible'])

    def test_real_code_collision_is_reserved_and_does_not_block_other_branches(self):
        self.enable_runtime_role()
        real=processes.save(self.reviewer,None,None,'demo-sie-09',dict(title='Eigener reservierter Prozess',description='Real',owner_id=s.actor(self.author)),True,True,'')
        before=s.query('SELECT * FROM ims_processes WHERE id=%s',[real])
        self.assertEqual(process_demo.install(self.reviewer),153)
        self.assertEqual(s.query('SELECT * FROM ims_processes WHERE id=%s',[real]),before)
        self.assertFalse(s.query("SELECT 1 FROM ims_processes WHERE code LIKE 'DEMO-SIE-09-%%'"))
        self.assertTrue(s.query("SELECT 1 FROM ims_processes WHERE code='DEMO-SIE-10' AND demo"))
        self.assertEqual(process_demo.install(self.reviewer),0)

    def test_industrial_catalogue_and_compact_demo_chain(self):
        from xml.etree import ElementTree as ET
        process_demo.install(self.reviewer)
        rows=s.query('SELECT * FROM ims_processes WHERE demo')
        roots=[row for row in rows if row['parent_id'] is None]
        self.assertEqual(len(roots),18)
        titles={json.loads(row['live'])['title'] for row in roots}
        self.assertTrue({'Produktion planen und steuern','Bauteile und Baugruppen fertigen','Anlagen instand halten','IT und Informationssicherheit betreiben','Energie und Umwelt im Betrieb steuern'}.issubset(titles))
        xml=self.client.get('/processes/').context['config']['xml']
        tree=ET.fromstring(xml)
        flows=tree.findall('.//{'+bpmn.BPMN+'}sequenceFlow')
        self.assertEqual(len(flows),7)
        by_code={row['code']:str(row['id']) for row in roots}
        self.assertTrue(any(edge.get('sourceRef')=='Process_'+by_code['DEMO-SIE-09'] and edge.get('targetRef')=='Process_'+by_code['DEMO-SIE-03'] for edge in flows))
        shapes=tree.findall('.//{http://www.omg.org/spec/DD/20100524/DC}Bounds')
        self.assertLessEqual(max(float(shape.get('x'))+float(shape.get('width')) for shape in shapes),1120)
        self.assertLessEqual(max(float(shape.get('y'))+float(shape.get('height')) for shape in shapes),1120)
        by_shape={shape.get('bpmnElement'):shape.find('{http://www.omg.org/spec/DD/20100524/DC}Bounds') for shape in tree.findall('.//{'+bpmn.DI+'}BPMNShape')}
        for edge in flows:
            source,target=by_shape[edge.get('sourceRef')],by_shape[edge.get('targetRef')]
            self.assertLess(float(source.get('y'))+float(source.get('height')),float(target.get('y')))
            self.assertEqual(source.get('x'),target.get('x'))
        for node in roots:
            diagram=self.client.get(f'/processes/{node["id"]}/')
            self.assertEqual(diagram.status_code,200)
            self.assertIn('IMS-PROCESS-ID:',diagram.context['config']['xml'])
            if node['code'] in demo_diagrams.ALTERNATIVES:
                model=ET.fromstring(diagram.context['config']['xml'])
                self.assertEqual(len(model.findall('.//{'+bpmn.BPMN+'}exclusiveGateway')),1)
                self.assertEqual(len(model.findall('.//{'+bpmn.BPMN+'}sequenceFlow')),5)
                names={edge.get('name') for edge in model.findall('.//{'+bpmn.BPMN+'}sequenceFlow')}
                self.assertTrue(set(demo_diagrams.ALTERNATIVES[node['code']][1:]).issubset(names))
