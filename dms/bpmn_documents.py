"""Document choices for process editing; public readers receive releases only."""
from django.urls import reverse
from . import services as s
from .previews import MAX_TEXT_PREVIEW_BYTES


def choices(user, identifiers=None, drafts=False):
    uid=s.actor(user) if user.is_authenticated else None
    rows=s.query('''SELECT d.id,d.number,d.document_type,coalesce(c.display_name,c.name) AS kind,
        v.title,d.responsible_department_id,dep.name AS department,released.id IS NOT NULL AS available,
        l.kind_slug,l.number_slug,
        (lower(reading.original_name) LIKE '%%.pdf' OR (lower(reading.original_name) LIKE '%%.txt' AND reading.size_bytes<=%s)) AS previewable
        FROM documents d JOIN document_categories c ON c.name=d.document_type
        LEFT JOIN document_versions released ON released.id=current_release(d.id)
        JOIN LATERAL (SELECT candidate.* FROM document_versions candidate
            WHERE candidate.document_id=d.id AND (candidate.id=released.id OR (%s AND can_read_version(%s,candidate.id)))
            ORDER BY (candidate.id=released.id) DESC NULLS LAST,candidate.major DESC,candidate.minor DESC,candidate.id DESC LIMIT 1) v ON true
        JOIN departments dep ON dep.id=d.responsible_department_id
        JOIN document_links l ON l.document_id=d.id
        LEFT JOIN LATERAL (SELECT f.original_name,f.size_bytes FROM version_files vf JOIN file_objects f ON f.id=vf.file_id
            WHERE vf.version_id=released.id ORDER BY CASE WHEN vf.purpose='RELEASE' THEN 0 WHEN lower(f.original_name) LIKE '%%.pdf' THEN 1 WHEN lower(f.original_name) LIKE '%%.txt' THEN 2 ELSE 3 END,f.id LIMIT 1) reading ON true
        WHERE d.active AND ((NOT d.login_required AND released.id IS NOT NULL) OR can_read_version(%s,v.id))
            AND (%s OR d.id=ANY(%s::bigint[])) ORDER BY d.number''',
        [MAX_TEXT_PREVIEW_BYTES,drafts,uid,uid,identifiers is None,identifiers or []])
    return [dict(id=row['id'],title=row['number']+' · '+row['title'],kind=row['kind'],document_type=row['document_type'],
        department=row['department'],department_id=row['responsible_department_id'],available=row['available'],
        url='/d/'+row['kind_slug']+'/'+row['number_slug']+'/' if row['available'] else None,
        preview_url=reverse('bpmn_document_preview',args=[row['id']]) if row['available'] and row['previewable'] else None) for row in rows]
