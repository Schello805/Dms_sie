"""Hierarchical process landscape, independent drafts and immutable published revisions."""
import json
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, transaction
from . import services as s
from .policies import require_qmb

MAX_DEPTH = 16
LEVELS = {1:'Kernprozess',2:'Hauptprozess',3:'Einzelprozess',4:'Arbeitsprozess',**{level:f'Teilprozess · Ebene {level}' for level in range(5,MAX_DEPTH+1)}}


def decode_payload(value):
    """Normalize JSONB across database adapters without copying decoded objects."""
    return json.loads(value) if isinstance(value, str) else value


def visible_ids():
    """Published, active process IDs with the same visibility policy as nodes(False).

    Turtle handoffs need no titles, drafts, paths, search expressions or BPMN flags.
    Prune unpublished/inactive branches during recursion, preserving demo filtering.
    """
    rows = s.query("""WITH RECURSIVE visible AS (
        SELECT id, demo FROM ims_processes
        WHERE parent_id IS NULL AND active AND live IS NOT NULL
        UNION ALL
        SELECT child.id, child.demo FROM ims_processes child
        JOIN visible parent ON child.parent_id = parent.id
        WHERE child.active AND child.live IS NOT NULL
    ) SELECT id FROM visible
      WHERE NOT demo OR (SELECT visible FROM process_demo_settings WHERE id)""")
    return {row['id'] for row in rows}


def nodes(manage=False, target=None, search=''):
    rows=s.query('''WITH RECURSIVE tree AS (
      SELECT p.*,true AS ancestors_visible,ARRAY[p.id] AS path FROM ims_processes p WHERE parent_id IS NULL
      UNION ALL SELECT p.*,t.ancestors_visible AND t.active AND t.live IS NOT NULL,t.path||p.id
      FROM ims_processes p JOIN tree t ON p.parent_id=t.id)
      SELECT id,parent_id,level,code,revision,active,updated_at,path,demo,
        EXISTS(SELECT 1 FROM process_bpmn b WHERE b.process_id=tree.id AND b.live_xml IS NOT NULL) AS has_bpmn,
        (draft IS DISTINCT FROM live) AS has_draft,
        CASE WHEN id=%s THEN live WHEN live IS NOT NULL THEN jsonb_build_object('title',live->>'title') END AS live,
        CASE WHEN %s THEN CASE WHEN id=%s THEN draft ELSE jsonb_build_object('title',draft->>'title') END END AS draft,
        (concat(code,' ',coalesce(live,draft)->>'title',' ',coalesce(live,draft)->>'description') ILIKE %s) AS search_match
      FROM tree WHERE (%s OR (active AND live IS NOT NULL AND ancestors_visible)) AND (NOT demo OR (SELECT visible FROM process_demo_settings WHERE id))
      ORDER BY lower(coalesce(live->>'title',draft->>'title')),id''',[target,manage,target,'%'+search+'%',manage])
    for row in rows:
        for key in ('draft','live'):
            row[key] = decode_payload(row[key])
        row['data']=row['live'] or row['draft']
        row['label']=LEVELS[row['level']]
        row['child_label']=LEVELS.get(row['level']+1,'')
    return rows


@transaction.atomic
def save(user,target,parent,code,data,publish,active,reason):
    actor=require_qmb(user)
    try:
        with transaction.atomic():
            return s.query('SELECT save_ims_process(%s,%s,%s,%s,%s::jsonb,%s,%s,%s) AS id',
                [actor,target,parent,code,json.dumps(data),publish,active,reason])[0]['id']
    except IntegrityError as error:
        raise ValidationError('Diese Prozesskennung ist bereits vergeben oder eine Zuordnung ist ungültig.') from error
    except DatabaseError as error:
        if getattr(error.__cause__,'sqlstate',None) in ('P0001','P0002'):
            raise ValidationError('Angaben prüfen: aktiver Verantwortlicher, richtige Hierarchie und Beschreibung. Vor einer Veröffentlichung müssen alle übergeordneten Prozesse veröffentlicht und aktiv sein.') from error
        raise
