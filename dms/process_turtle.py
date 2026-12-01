"""Published process handoffs and a small, role-safe Turtle read model."""
import re
from collections import defaultdict
from xml.etree.ElementTree import ParseError

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException
from django.http import Http404
from django.urls import reverse

from . import bpmn, processes, services as s
from .policies import is_qmb

FIELDS = ('inputs', 'outputs', 'responsibilities', 'resources', 'methods', 'criteria')
PROCESS_LINK = re.compile(r'IMS-PROCESS-ID:([1-9][0-9]{0,18})')
MAX_PROCESS_ID = 9223372036854775807


def _sequence_links(root):
    elements = {item.get('id'): item for item in root.iter() if item.get('id')}
    links = {}
    for identifier, item in elements.items():
        for doc in item.findall('{' + bpmn.BPMN + '}documentation'):
            match = PROCESS_LINK.fullmatch(doc.text or '')
            if match and int(match[1]) <= MAX_PROCESS_ID:
                links[identifier] = int(match[1])

    before, after = defaultdict(list), defaultdict(list)
    for edge in root.iter('{' + bpmn.BPMN + '}sequenceFlow'):
        source, target = edge.get('sourceRef'), edge.get('targetRef')
        before[target].append(source)
        after[source].append(target)
    return elements, links, before, after


def neighbours(xml, target, visible):
    """Nearest linked processes along sequence flows, through events/gateways only.

    Associations describe structure, not handoffs. Hidden or unlinked activities
    terminate a path instead of inventing a shortcut around them.
    """
    try:
        root = fromstring(xml, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (ParseError, DefusedXmlException, ValueError):
        return set(), set()

    elements, links, before, after = _sequence_links(root)
    starts = {identifier for identifier, value in links.items() if value == target}

    def walk(graph):
        found, seen = set(), set(starts)
        pending = [node for start in starts for node in graph[start]]
        while pending:
            identifier = pending.pop()
            if identifier in seen:
                continue
            seen.add(identifier)
            if identifier in links:
                related = links[identifier]
                if related in visible and related != target:
                    found.add(related)
                continue
            item = elements.get(identifier)
            if item is None:
                continue
            kind = item.tag.rsplit('}', 1)[-1]
            if kind.endswith('Gateway') or kind.endswith('Event'):
                pending.extend(graph[identifier])
        return found

    return walk(before), walk(after)


def _handoff_record(row):
    data = processes.decode_payload(row['live'])
    return {
        'id': row['id'],
        'title': data['title'],
        'code': row['code'],
        'inputs': data.get('inputs', ''),
        'outputs': data.get('outputs', ''),
        'url': reverse('process_detail', args=[row['id']]),
    }


def related(target, visible=None):
    if visible is None:
        visible = processes.visible_ids()
    if target not in visible:
        return [], []

    previous, following = set(), set()
    diagrams = s.query('''SELECT live_xml FROM process_bpmn WHERE live_xml LIKE %s
        AND (process_id IS NULL OR process_id=ANY(%s::bigint[]))''',
        ['%IMS-PROCESS-ID:' + str(target) + '%', sorted(visible)])
    for diagram in diagrams:
        incoming, outgoing = neighbours(diagram['live_xml'], target, visible)
        previous.update(incoming)
        following.update(outgoing)

    identifiers = previous | following
    if not identifiers:
        return [], []
    rows = s.query('''SELECT p.id,p.code,p.live FROM ims_processes p
        WHERE p.active AND p.live IS NOT NULL AND p.id=ANY(%s::bigint[])
        ORDER BY lower(p.live->>'title'),p.id''', [sorted(identifiers)])
    records = [_handoff_record(row) for row in rows]
    return ([item for item in records if item['id'] in previous],
            [item for item in records if item['id'] in following])


def details(user, target, current=None):
    if current is None:
        current = next((node for node in processes.nodes(is_qmb(user), target)
                        if node['id'] == target), None)
    if current is None:
        raise Http404

    data = current['data']
    owner = s.query('SELECT display_name FROM users WHERE id=%s', [data['owner_id']])
    visible = processes.visible_ids()
    previous, following = related(target, visible)
    parent = None
    if current['parent_id'] in visible:
        rows = s.query('SELECT id,code,live FROM ims_processes WHERE id=%s AND active AND live IS NOT NULL',
                       [current['parent_id']])
        if rows:
            parent = _handoff_record(rows[0])
    from . import bpmn_documents
    documents=bpmn_documents.choices(user,data.get('documents',[])) if data.get('documents') else []
    return {
        'title': data['title'],
        'description': data.get('description', '')[:2000],
        'owner': owner[0]['display_name'] if owner else 'Nicht zugeordnet',
        'url': reverse('process_detail', args=[target]),
        'parent': parent,
        'documents': documents,
        'previous': previous,
        'following': following,
        **{field: data.get(field, '') for field in FIELDS},
    }
