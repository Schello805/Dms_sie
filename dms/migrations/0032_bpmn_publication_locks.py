from pathlib import Path
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('dms', '0031_bpmn_document_publication')]
    operations = [migrations.RunSQL((Path(__file__).resolve().parents[2] / 'db/032_bpmn_publication_locks.sql').read_text())]
