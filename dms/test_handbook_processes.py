from xml.etree import ElementTree as ET

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from . import bpmn, company_processes, handbook_processes as handbook, processes, process_demo, process_map, services as s, tests as fixtures


class HandbookProcessTests(TestCase):
    setUp = fixtures.WorkflowTests.setUp
    enable_runtime_role = fixtures.WorkflowTests.enable_runtime_role

    def set_demo_visible(self):
        process_demo.toggle(self.reviewer, True)

    def test_catalogue_groups_sites_layout_and_drilldown(self):
        self.enable_runtime_role()
        company, count = handbook.ensure(self.reviewer)
        self.assertGreater(count, 45)
        self.assertFalse(process_demo.state()['visible'])
        self.set_demo_visible()
        nodes = processes.nodes(False)
        by_code = {node['code']: node for node in nodes}
        for key, title, group in handbook.GROUPS:
            node = by_code[handbook.PREFIX+key]
            self.assertEqual(node['parent_id'], company)
            self.assertEqual(node['group_label'], title)
            self.assertEqual(node['process_group'], group)
        operations = by_code[handbook.PREFIX+'OPERATIONS']
        production = by_code[handbook.PREFIX+'OPERATIONS-PRODUCTION']
        self.assertEqual(production['parent_id'], operations['id'])
        self.assertEqual(production['process_group'], 'core')
        current = next(node for node in processes.nodes(False, production['id']) if node['id'] == production['id'])
        self.assertEqual(current['data']['sites'], 'Herrieden, Oelsnitz')
        page = self.client.get('/processes/')
        xml = page.context['config']['xml']
        root = ET.fromstring(xml)
        groups = root.findall('.//{'+bpmn.BPMN+'}subProcess')
        self.assertEqual([item.get('name') for item in groups], ['Managementprozesse', 'Kernprozesse', 'Unterstützungsprozesse'])
        shapes = {shape.get('bpmnElement'): shape for shape in root.findall('.//{'+bpmn.DI+'}BPMNShape')}
        self.assertEqual(shapes['HB_CORE'].get('{'+handbook.BIOC+'}fill'), '#ffffff')
        for suffix, title in handbook.MANAGEMENT + handbook.SUPPORT:
            self.assertIn(f'IMS-PROCESS-ID:{by_code[handbook.PREFIX+suffix]["id"]}', xml)
            self.assertEqual(by_code[handbook.PREFIX+suffix]['data']['title'], title)
        self.assertNotIn('CustomerInput', xml)
        self.assertNotIn('HB_Link_', xml)
        for key in ('SALES', 'DEVELOPMENT', 'FERTIGUNG', 'SERVICE'):
            identifier = by_code[handbook.PREFIX+key]['id']
            self.assertEqual(self.client.get(f'/processes/{identifier}/').status_code, 200)
            self.assertIn(f'IMS-PROCESS-ID:{identifier}', xml)
        fertility=by_code[handbook.PREFIX+'FERTIGUNG']
        children=[node for node in nodes if node['parent_id']==fertility['id']]
        self.assertEqual({node['data']['title'] for node in children}, {'Herstellung und Montage von RVM-Automaten','Herstellung und Montage von Vending-Automaten'})
        infrastructure=by_code[handbook.PREFIX+'IT-INFRA']
        self.assertEqual(infrastructure['parent_id'],by_code[handbook.PREFIX+'IT']['id'])
        self.assertEqual(len([node for node in nodes if node['parent_id']==infrastructure['id']]),4)
        self.assertIn('IMS-SIMPLE-LANDSCAPE-V1', s.query('SELECT live_xml FROM process_bpmn WHERE process_id=%s', [company])[0]['live_xml'])
        versions = s.query('SELECT process_id,edit_version FROM process_bpmn ORDER BY process_id')
        self.assertEqual(handbook.ensure(self.reviewer), (company, 0))
        projected = process_map.visible_xml(xml, set())
        self.assertNotIn('Kunde', projected)
        self.assertNotIn('Anfrage', projected)
        self.assertNotIn('HB_CORE', projected)
        from . import process_turtle
        assembly = by_code[handbook.PREFIX+'OPERATIONS-PRODUCTION-VENDING-ASSEMBLY']
        info = process_turtle.details(self.reader, assembly['id'])
        self.assertEqual(info['previous'][0]['outputs'], info['inputs'])
        self.assertEqual(info['following'][0]['inputs'], info['outputs'])
        self.assertEqual(s.query('SELECT process_id,edit_version FROM process_bpmn ORDER BY process_id'), versions)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get(f'/processes/{production["id"]}/edit/').context['form']['sites'].value(), 'Herrieden, Oelsnitz')

    def test_enabled_demo_survives_saved_empty_landscape(self):
        self.enable_runtime_role()
        handbook.ensure(self.reviewer)
        self.set_demo_visible()
        empty = ET.fromstring(bpmn.EMPTY)
        plane = empty.find('.//{' + bpmn.DI + '}BPMNPlane')
        for item in list(plane):
            plane.remove(item)
        empty_xml = ET.tostring(empty, encoding='unicode')
        bpmn.save(self.reviewer, None, empty_xml, 0, True)
        before = s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0]
        response = self.client.get('/processes/')
        self.assertIn('HB_CORE', response.context['config']['xml'])
        self.assertEqual(s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0], before)
        process_demo.toggle(self.reviewer, False)
        response = self.client.get('/processes/')
        self.assertNotIn('HB_CORE', response.context['config']['xml'])
        process_demo.toggle(self.reviewer, True)
        self.assertIn('HB_CORE', self.client.get('/processes/').context['config']['xml'])

    def test_neutral_style_preserves_legacy_geometry_and_links(self):
        self.enable_runtime_role()
        handbook.ensure(self.reviewer)
        self.set_demo_visible()
        xml = handbook.overview(processes.nodes(False))
        legacy = xml.replace('#ffffff', '#d1e9ce')
        styled = handbook.neutral_diagram(legacy)
        before, after = ET.fromstring(legacy), ET.fromstring(styled)
        for tree in (before, after):
            for shape in tree.findall('.//{' + bpmn.DI + '}BPMNShape'):
                shape.attrib.pop('{' + handbook.BIOC + '}fill', None)
                shape.attrib.pop('{' + handbook.BIOC + '}stroke', None)
        self.assertEqual(ET.tostring(before), ET.tostring(after))
        self.assertNotIn('#d1e9ce', styled)
        self.assertEqual(handbook.neutral_diagram(bpmn.EMPTY), bpmn.EMPTY)

    def test_sync_command_updates_only_generated_map_and_preserves_visibility(self):
        from django.core.management import call_command
        self.enable_runtime_role()
        handbook.ensure(self.reviewer)
        self.set_demo_visible()
        legacy=handbook.legacy_overview(processes.nodes(False))
        bpmn.save(self.reviewer,None,legacy,0,True)
        process_demo.toggle(self.reviewer,False)
        call_command('sync_demo_processes')
        self.assertFalse(process_demo.state()['visible'])
        model=s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0]
        self.assertIn('IMS-SIMPLE-LANDSCAPE-V1',model['live_xml'])
        bpmn.save(self.reviewer,None,bpmn.EMPTY,model['edit_version'],False)
        before=s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0]
        call_command('sync_demo_processes')
        self.assertEqual(s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0],before)

    def test_all_landscape_processes_have_children_turtle_and_published_example_kpi(self):
        from . import process_controls
        self.enable_runtime_role()
        handbook.ensure(self.reviewer)
        rows=s.query('SELECT * FROM ims_processes WHERE demo')
        by_code={row['code']:row for row in rows}
        for suffix,_ in handbook.MANAGEMENT+handbook.SIMPLE_CORE+handbook.SUPPORT:
            parent=by_code[handbook.PREFIX+suffix]
            self.assertTrue(any(row['parent_id']==parent['id'] for row in rows),suffix)
            data=processes.decode_payload(parent['live'])
            for field in ('inputs','outputs','responsibilities','resources','methods','criteria'):
                self.assertTrue(data.get(field), (suffix,field))
            summary=process_controls.turtle_summary(self.reader,parent['id'],data)
            self.assertEqual(len(summary['items']),1,suffix)
            self.assertIn('DEMO:',summary['items'][0]['data']['title'])
        self.assertEqual(s.query('SELECT count(*) AS n FROM process_measurements')[0]['n'],0)

    def test_turtle_seed_preserves_user_fields_and_is_not_reapplied(self):
        self.enable_runtime_role()
        handbook.ensure(self.reviewer)
        node=s.query('SELECT * FROM ims_processes WHERE code=%s',[handbook.PREFIX+'STRATEGY'])[0]
        data=processes.decode_payload(node['live'])
        data['resources']='Eigene Arbeitsmittel'
        data['methods']=''
        processes.save(self.reviewer,node['id'],node['parent_id'],node['code'],data,True,True,'Eigene Bearbeitung')
        before=s.query('SELECT * FROM ims_processes WHERE id=%s',[node['id']])[0]
        count=s.query('SELECT count(*) AS n FROM process_controls')[0]['n']
        handbook.ensure(self.reviewer)
        self.assertEqual(s.query('SELECT * FROM ims_processes WHERE id=%s',[node['id']])[0],before)
        self.assertEqual(s.query('SELECT count(*) AS n FROM process_controls')[0]['n'],count)

    def test_seed_does_not_publish_existing_unreviewed_kpi_definitions(self):
        from unittest.mock import patch
        from datetime import date
        from . import process_controls
        self.enable_runtime_role()
        with patch('dms.demo_turtle_data.enrich'):
            handbook.ensure(self.reviewer)
        node=s.query('SELECT * FROM ims_processes WHERE code=%s',[handbook.PREFIX+'STRATEGY'])[0]
        data=processes.decode_payload(node['live'])
        kpi=dict(title='Eigene noch nicht veröffentlichte Definition',owner_id=data['owner_id'],description='Eigene Formel',source='Eigene Quelle',unit='%',direction='gte',target='90',interval_months=1,first_due=date.today().isoformat(),publish_in_turtle=True)
        process_controls.save(self.reviewer,node['id'],None,'kpi',kpi,True,0,'Eigene Definition')
        handbook.ensure(self.reviewer)
        self.assertEqual(s.query('SELECT * FROM ims_processes WHERE id=%s',[node['id']])[0],node)
        self.assertEqual(process_controls.turtle_summary(self.reader,node['id'],data)['items'],[])

    def test_existing_drawings_custom_content_and_identifiers_are_preserved(self):
        self.enable_runtime_role()
        company = company_processes.ensure(self.reviewer)
        company_model = s.query('SELECT * FROM process_bpmn WHERE process_id=%s', [company])[0]
        bpmn.save(self.reviewer, company, bpmn.EMPTY, company_model['edit_version'], False)
        before = s.query('SELECT * FROM process_bpmn WHERE process_id=%s', [company])[0]
        handbook.ensure(self.reviewer)
        self.assertEqual(s.query('SELECT * FROM process_bpmn WHERE process_id=%s', [company])[0], before)
        self.set_demo_visible()
        node = next(node for node in processes.nodes(True) if node['code'] == handbook.PREFIX+'IMS')
        data = dict(next(item for item in processes.nodes(True, node['id']) if item['id'] == node['id'])['draft'])
        data['title'] = 'Eigene IMS-Angaben'
        processes.save(self.reviewer, node['id'], node['parent_id'], node['code'], data, False, True, '')
        handbook.ensure(self.reviewer)
        current = next(item for item in processes.nodes(True, node['id']) if item['id'] == node['id'])
        self.assertEqual(current['draft']['title'], 'Eigene IMS-Angaben')

    def test_preview_preserves_public_map_and_existing_draft_and_roles(self):
        self.enable_runtime_role()
        draft = bpmn.EMPTY.replace('name="Start"', 'name="Eigene Zeichnung"')
        bpmn.save(self.reviewer, None, bpmn.EMPTY, 0, True)
        bpmn.save(self.reviewer, None, draft, 1, False)
        self.client.force_login(self.reviewer)
        response = self.client.post('/processes/demo/', {'action': 'handbook'})
        self.assertRedirects(response, '/processes/?edit=1&structure=handbook')
        model = s.query('SELECT * FROM process_bpmn WHERE process_id IS NULL')[0]
        self.assertEqual(model['live_xml'], bpmn.EMPTY)
        self.assertEqual(model['draft_xml'], draft)
        page = self.client.get(response.url)
        self.assertTrue(page.context['config']['initialDirty'])
        self.assertIn('IMS-SIMPLE-LANDSCAPE-V1', page.context['config']['xml'])
        for user in (self.reader, self.author, self.approver):
            with self.assertRaises(PermissionDenied):
                handbook.ensure(user)
        process_demo.toggle(self.reviewer, False)
        self.client.logout()
        self.assertNotIn('Managementprozesse', self.client.get('/processes/').context['config']['xml'])

    def test_group_inheritance_uses_released_metadata(self):
        self.enable_runtime_role()
        data = dict(title='Management', description='Beschreibung', owner_id=s.actor(self.author), process_group='management')
        parent = processes.save(self.reviewer, None, None, 'GROUP', data, True, True, '')
        child = processes.save(self.reviewer, None, parent, 'GROUP-CHILD', dict(data, title='Unterprozess', process_group=''), True, True, '')
        self.assertEqual(next(node for node in processes.nodes(False) if node['id'] == child)['process_group'], 'management')
        processes.save(self.reviewer, parent, None, 'GROUP', dict(data, process_group='support'), False, True, '')
        self.assertEqual(next(node for node in processes.nodes(False) if node['id'] == child)['process_group'], 'management')
        with self.assertRaises(ValidationError):
            processes.save(self.reviewer, None, None, 'INVALID-GROUP', dict(data, process_group='bad'), True, True, '')

    def test_unrelated_prefixed_process_and_deactivated_demo_are_preserved(self):
        self.enable_runtime_role()
        real = processes.save(self.reviewer, None, None, handbook.PREFIX+'OWN',
                              dict(title='Eigener Prozess', description='Beschreibung', owner_id=s.actor(self.author)), True, True, '')
        handbook.ensure(self.reviewer)
        self.assertFalse(s.query('SELECT 1 FROM process_bpmn WHERE process_id=%s', [real]))
        self.set_demo_visible()
        node = next(node for node in processes.nodes(True) if node['code'] == handbook.PREFIX+'IT')
        data = next(item for item in processes.nodes(True, node['id']) if item['id'] == node['id'])['draft']
        processes.save(self.reviewer, node['id'], node['parent_id'], node['code'], data, False, False, '')
        versions = s.query('SELECT process_id,edit_version FROM process_bpmn ORDER BY process_id')
        with self.assertRaises(ValidationError):
            handbook.ensure(self.reviewer)
        self.assertFalse(s.query('SELECT active FROM ims_processes WHERE id=%s', [node['id']])[0]['active'])
        self.assertEqual(s.query('SELECT process_id,edit_version FROM process_bpmn ORDER BY process_id'), versions)
