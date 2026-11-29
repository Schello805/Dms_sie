from pathlib import Path
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('dms', '0033_landscape_bpmn')]
    operations = [migrations.RunSQL((Path(__file__).resolve().parents[2] / 'db/034_process_depth.sql').read_text())]
