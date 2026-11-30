import json
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from . import bpmn, company_processes, demo_diagrams, demo_process_io, process_demo, process_map, process_turtle, processes, services as s, tests as fixtures


class DemoHandoffTests(TestCase):
    setUp=fixtures.WorkflowTests.setUp
    enable_runtime_role=fixtures.WorkflowTests.enable_runtime_role

    def rows(self):
        result={}
        for row in s.query('SELECT * FROM ims_processes WHERE demo'):
            for key in ('draft','live'):
                if isinstance(row[key],str):row[key]=json.loads(row[key])
            row['data']=row['live'] or row['draft'];result[row['code']]=row
        return result

    def test_new_demos_have_matching_published_handoffs_including_boundaries(self):
        self.enable_runtime_role();company_processes.ensure(self.reviewer);process_demo.toggle(self.reviewer,True)
        rows=self.rows();self.assertEqual(len(rows),28)
        for code,expected in demo_process_io.RECIPES.items():
            self.assertEqual({key:rows[code]['live'][key] for key in ('inputs','outputs')},expected)
            info=process_turtle.details(self.reader,rows[code]['id'])
            for previous in info['previous']:self.assertEqual(previous['outputs'],info['inputs'],code)
            for following in info['following']:self.assertEqual(following['inputs'],info['outputs'],code)
        for kind in ('VENDING','RVM'):
            prefix='DEMO-SIE-'+kind
            planning=process_turtle.details(self.reader,rows[prefix+'-PLANNING']['id'])
            assembly=process_turtle.details(self.reader,rows[prefix+'-ASSEMBLY']['id'])
            self.assertIn(rows[prefix+'-ORDER']['id'],[item['id'] for item in planning['previous']])
            self.assertIn(rows[prefix+'-PARTS']['id'],[item['id'] for item in assembly['previous']])
            self.assertIn(rows[prefix+'-INSPECTION']['id'],[item['id'] for item in assembly['following']])
        service=process_turtle.details(self.reader,rows['DEMO-SIE-SERVICE-PLAN']['id'])
        self.assertIn(rows['DEMO-SIE-SERVICE-REQUEST']['id'],[item['id'] for item in service['previous']])

    def test_existing_empty_demos_and_untouched_maps_are_upgraded_once(self):
        self.enable_runtime_role();company_processes.ensure(self.reviewer)
        rows=self.rows();identifiers={row['id'] for row in rows.values()}
        for row in rows.values():
            data=dict(row['live'],inputs='',outputs='')
            processes.save(self.reviewer,row['id'],row['parent_id'],row['code'],data,True,True,'Alten Demostand nachstellen.')
        rows=self.rows()
        for kind in ('VENDING','RVM'):
            prefix='DEMO-SIE-'+kind
            for suffix,steps in [('PRODUCTION',demo_process_io.PRODUCTION_STEPS),('MANUFACTURING',('PARTS','ASSEMBLY'))]:
                parent=rows[prefix+'-'+suffix];children=[rows[prefix+'-'+step] for step in steps]
                original=process_map.hierarchy(parent,children) if suffix=='PRODUCTION' else demo_diagrams.build(dict(title=parent['data']['title'],code=parent['code']),[dict(id=child['id'],title=child['data']['title']) for child in children])
                bpmn.save(self.reviewer,parent['id'],original,1,True,'Alte generierte Übersicht nachstellen.')
        self.assertFalse(process_demo.state()['visible'])
        result=demo_process_io.update_existing(self.reviewer)
        self.assertEqual(result,dict(updated=28,diagrams=4,preserved=0))
        self.assertFalse(process_demo.state()['visible'])
        rows=self.rows();self.assertEqual({row['id'] for row in rows.values()},identifiers)
        for code,row in rows.items():self.assertEqual({key:row['live'][key] for key in ('inputs','outputs')},demo_process_io.fields(code))
        versions=s.query('SELECT process_id,edit_version FROM process_bpmn ORDER BY process_id')
        self.assertEqual(demo_process_io.update_existing(self.reviewer),dict(updated=0,diagrams=0,preserved=0))
        self.assertEqual(s.query('SELECT process_id,edit_version FROM process_bpmn ORDER BY process_id'),versions)

    def test_custom_values_drafts_real_processes_and_inactive_nodes_are_preserved(self):
        self.enable_runtime_role();company_processes.ensure(self.reviewer);rows=self.rows()
        order=rows['DEMO-SIE-VENDING-ORDER'];data=dict(order['live'],inputs='Eigener Eingang',outputs='')
        processes.save(self.reviewer,order['id'],order['parent_id'],order['code'],data,True,True,'Eigene Angabe.')
        assembly=rows['DEMO-SIE-RVM-ASSEMBLY'];draft=dict(assembly['live'],outputs='',resources='Unveröffentlichter eigener Stand')
        processes.save(self.reviewer,assembly['id'],assembly['parent_id'],assembly['code'],draft,False,True,'')
        production=rows['DEMO-SIE-RVM-PRODUCTION']
        bpmn.save(self.reviewer,production['id'],bpmn.EMPTY,1,False,'Eigene Zeichnung.')
        before=s.query('SELECT * FROM process_bpmn WHERE process_id=%s',[production['id']])[0]
        inactive=rows['DEMO-SIE-SERVICE-WORK'];processes.save(self.reviewer,inactive['id'],inactive['parent_id'],inactive['code'],inactive['live'],False,False,'')
        real=processes.save(self.reviewer,None,None,'REAL-IO',dict(title='Realer Prozess',description='Kein Demo',owner_id=s.actor(self.reviewer),inputs='',outputs=''),True,True,'')
        result=demo_process_io.update_existing(self.reviewer);after=self.rows()
        self.assertEqual(after[order['code']]['live']['inputs'],'Eigener Eingang')
        self.assertEqual(after[order['code']]['live']['outputs'],demo_process_io.fields(order['code'])['outputs'])
        self.assertEqual(after[assembly['code']]['draft'],draft)
        self.assertFalse(after[inactive['code']]['active'])
        self.assertEqual(s.query('SELECT * FROM process_bpmn WHERE process_id=%s',[production['id']])[0],before)
        self.assertEqual(s.query('SELECT revision FROM ims_processes WHERE id=%s',[real])[0]['revision'],1)
        self.assertGreaterEqual(result['preserved'],3)
        for user in (self.author,self.reader,self.approver):
            with self.assertRaises(PermissionDenied):demo_process_io.update_existing(user)
            self.client.force_login(user)
            self.assertEqual(self.client.post('/processes/demo/',{'action':'handoffs'}).status_code,403)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.post('/processes/demo/',{'action':'handoffs'}).status_code,302)

    def test_unchanged_upgrade_reads_all_candidate_diagrams_once(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        self.enable_runtime_role()
        company_processes.ensure(self.reviewer)
        with CaptureQueriesContext(connection) as captured:
            result = demo_process_io.update_existing(self.reviewer)
        self.assertEqual(result, dict(updated=0, diagrams=0, preserved=0))
        reads = [query['sql'] for query in captured
                 if ''.join(query['sql'].lower().split()).startswith('select*fromprocess_bpmnwhereprocess_id')]
        self.assertEqual(len(reads), 1)
