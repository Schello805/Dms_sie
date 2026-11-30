from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase

from . import process_controls as controls, processes, services as s, tests as fixtures


class TurtleEditingTests(TestCase):
    setUp = fixtures.WorkflowTests.setUp
    enable_runtime_role = fixtures.WorkflowTests.enable_runtime_role

    def root(self):
        return processes.save(self.reviewer, None, None, 'TURTLE-EDIT', dict(
            title='Turtle-Test', description='Beschreibung', owner_id=s.actor(self.author),
            inputs='Original-Input', outputs='Original-Output', resources='Maschine'), True, True, '')

    def definition(self, title='Termintreue', public=False):
        return dict(title=title, description='Pünktliche / alle Lieferungen × 100',
                    source='ERP', owner_id=s.actor(self.author), unit='%', direction='gte',
                    target='95', interval_months=1, first_due=date.today().isoformat(),
                    publish_in_turtle=public)

    def publish(self, target):
        node = next(node for node in processes.nodes(True, target) if node['id'] == target)
        return processes.save(self.reviewer, target, None, node['code'], node['draft'], True, True, '')

    def test_section_edits_merge_draft_preserve_fields_and_reject_stale_forms(self):
        self.enable_runtime_role()
        target = self.root()
        url = f'/processes/{target}/turtle/input/'
        self.client.force_login(self.reviewer)
        page = self.client.get(url)
        token = page.context['form']['expected'].value()
        self.assertContains(page, 'name="inputs"')
        self.assertNotContains(page, 'name="outputs"')
        self.assertEqual(self.client.post(url, {'inputs': 'Neuer Input', 'expected': token, 'action': 'save'}).status_code, 302)
        node = processes.nodes(True, target)[0]
        self.assertEqual(node['draft']['outputs'], 'Original-Output')
        self.assertEqual(node['draft']['inputs'], 'Neuer Input')
        self.assertEqual(node['live']['inputs'], 'Original-Input')
        response = self.client.post(url, {'inputs': 'Veralteter Input', 'expected': token, 'action': 'publish'})
        self.assertContains(response, 'inzwischen geändert')
        token = self.client.get(url).context['form']['expected'].value()
        response = self.client.post(url, {'inputs': 'Freigegebener Input', 'expected': token,
                                         'outputs': 'Manipulierter Output', 'action': 'publish'})
        self.assertEqual(response.status_code, 302)
        node = processes.nodes(True, target)[0]
        self.assertEqual(node['live']['inputs'], 'Freigegebener Input')
        self.assertEqual(node['live']['outputs'], 'Original-Output')
        self.assertContains(self.client.post(url, {'inputs': 'X', 'expected': 'invalid'}), 'ungültig')
        self.assertEqual(self.client.get(f'/processes/{target}/turtle/invalid/').status_code, 404)
        for user in (self.reader, self.author, self.approver):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, {'inputs': 'X', 'expected': token}).status_code, 403)

    def test_public_snapshots_and_private_measurements_are_separate(self):
        self.enable_runtime_role()
        target = self.root()
        definition = self.definition(public=True)
        identifier = controls.save(self.reviewer, target, None, 'kpi', definition, True, 0, '')
        controls.measure(self.reviewer, identifier, date.today(), Decimal('96.123456'), 'Private Messnotiz', 1)
        self.assertNotContains(self.client.get(f'/processes/{target}/?turtle=1'), 'Termintreue')
        self.publish(target)
        response = self.client.get(f'/processes/{target}/?turtle=1')
        self.assertContains(response, 'Termintreue')
        self.assertNotContains(response, '96,123456')
        self.assertNotContains(response, 'Private Messnotiz')
        self.assertNotContains(response, 'Messwert erfassen / Verlauf')
        self.assertNotContains(response, 'ERP')
        self.client.force_login(self.reviewer)
        self.assertContains(self.client.get(f'/processes/{target}/?turtle=1'), '96,123456')
        controls.save(self.reviewer, target, identifier, 'kpi', dict(definition, title='Neue interne Definition', target='99'), True, 1, '')
        response = self.client.get(f'/processes/{target}/?turtle=1')
        self.assertContains(response, 'Definition noch nicht im Prozess veröffentlicht')
        self.assertContains(response, 'Messwert gehört zu früherer Definition')
        self.client.logout()
        response = self.client.get(f'/processes/{target}/?turtle=1')
        self.assertContains(response, 'Termintreue')
        self.assertNotContains(response, 'Neue interne Definition')
        self.publish(target)
        self.assertContains(self.client.get(f'/processes/{target}/?turtle=1'), 'Neue interne Definition')
        self.assertEqual(len(s.query('SELECT * FROM process_measurements WHERE control_id=%s', [identifier])), 1)

    def test_kpi_summary_limit_missing_stale_and_measurement_does_not_republish(self):
        self.enable_runtime_role()
        target = self.root()
        identifiers = [controls.save(self.reviewer, target, None, 'kpi', self.definition('Kennzahl '+str(i)), True, 0, '') for i in range(4)]
        controls.measure(self.reviewer, identifiers[0], date.today()-timedelta(days=90), Decimal('96'), '', 1)
        self.publish(target)
        node = processes.nodes(True, target)[0]
        before = node['revision']
        summary = controls.turtle_summary(self.reviewer, target, node['data'])
        self.assertEqual(len(summary['items']), 3)
        self.assertEqual(summary['more'], 1)
        self.assertEqual(summary['items'][0]['status'], 'Messwert veraltet')
        self.assertEqual(summary['items'][1]['status'], 'Noch kein Messwert')
        self.assertFalse(any(item['pending'] for item in summary['items']))
        controls.measure(self.reviewer, identifiers[0], date.today(), Decimal('96'), '', 1)
        summary = controls.turtle_summary(self.reviewer, target, node['data'])
        self.assertEqual(summary['items'][0]['status'], 'Ziel erreicht')
        self.assertEqual(processes.nodes(True, target)[0]['revision'], before)
        self.client.force_login(self.reviewer)
        preview = self.client.get(f'/processes/{target}/turtle/criteria/')
        self.assertContains(preview, 'Kennzahlen im nächsten Prozessstand')
        self.assertContains(preview, 'Kennzahl 3')
        self.assertEqual(len(preview.context['definitions']), 4)
        self.assertEqual(controls.turtle_summary(self.reader, target, node['data'])['items'], [])

    def test_caller_cannot_forge_published_definition_snapshot(self):
        self.enable_runtime_role()
        target = self.root()
        node = processes.nodes(True, target)[0]
        data = dict(node['draft'], kpi_definitions=[{'id': 99, 'data': {'title': 'Forged'}}])
        processes.save(self.reviewer, target, None, node['code'], data, True, True, '')
        self.assertNotIn('kpi_definitions', processes.nodes(True, target)[0]['live'])
