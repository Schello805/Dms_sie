from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from dms import handbook_processes, process_demo, services as s
from dms.policies import is_qmb


class Command(BaseCommand):
    help = 'Bestehende Demo-Hierarchie ergänzen; eigene Inhalte und Zeichnungen erhalten.'

    def handle(self, *args, **options):
        if not process_demo.state()['handbook']:
            self.stdout.write('Keine Handbuch-Demo vorhanden; keine Daten angelegt.')
            return
        for row in s.query('SELECT auth_user_id FROM users WHERE active AND auth_user_id IS NOT NULL ORDER BY id'):
            user=get_user_model().objects.filter(pk=row['auth_user_id'],is_active=True).first()
            if user and is_qmb(user):
                _,count=handbook_processes.ensure(user)
                self.stdout.write(f'Demo-Prozesshierarchie aktualisiert: {count} Prozesse ergänzt.')
                return
        self.stdout.write('Kein aktiver QMB vorhanden; Demo unverändert.')
