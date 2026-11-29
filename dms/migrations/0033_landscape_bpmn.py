from pathlib import Path
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('dms', '0032_bpmn_publication_locks')]
    operations = [migrations.RunSQL((Path(__file__).resolve().parents[2] / 'db/033_landscape_bpmn.sql').read_text())]
