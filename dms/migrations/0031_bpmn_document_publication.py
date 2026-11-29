from pathlib import Path
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('dms', '0030_process_bpmn')]
    operations = [migrations.RunSQL((Path(__file__).resolve().parents[2] / 'db/031_bpmn_document_publication.sql').read_text())]
