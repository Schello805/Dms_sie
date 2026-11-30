"""Published process handoffs and a small, role-safe Turtle read model."""
import json
import re
from collections import defaultdict
from xml.etree.ElementTree import ParseError
from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException
from django.http import Http404
from django.urls import reverse
from . import bpmn, processes, services as s
from .policies import is_qmb

FIELDS=('inputs','outputs','responsibilities','resources','methods','criteria')


def neighbours(xml,target,visible):
    """Nearest linked processes along sequence flows, through events/gateways only.

    Associations describe structure, not handoffs. Hidden or unlinked activities
    terminate a path instead of inventing a shortcut around them.
    """
    try:root=fromstring(xml,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    except (ParseError,DefusedXmlException,ValueError):return set(),set()
    elements={item.get('id'):item for item in root.iter() if item.get('id')}
    links={}
    for identifier,item in elements.items():
        for doc in item.findall('{'+bpmn.BPMN+'}documentation'):
            match=re.fullmatch(r'IMS-PROCESS-ID:([1-9][0-9]{0,18})',doc.text or '')
            if match and int(match[1])<=9223372036854775807:links[identifier]=int(match[1])
    before=defaultdict(list);after=defaultdict(list)
    for edge in root.iter('{'+bpmn.BPMN+'}sequenceFlow'):
        before[edge.get('targetRef')].append(edge.get('sourceRef'))
        after[edge.get('sourceRef')].append(edge.get('targetRef'))
    starts={identifier for identifier,value in links.items() if value==target}
    def walk(graph):
        found=set();seen=set(starts);pending=[node for start in starts for node in graph[start]]
        while pending:
            identifier=pending.pop()
            if identifier in seen:continue
            seen.add(identifier)
            if identifier in links:
                related=links[identifier]
                if related in visible and related!=target:found.add(related)
                continue
            item=elements.get(identifier)
            if item is None:continue
            kind=item.tag.rsplit('}',1)[-1]
            if kind.endswith('Gateway') or kind.endswith('Event'):pending.extend(graph[identifier])
        return found
    return walk(before),walk(after)


def related(target):
    visible={node['id'] for node in processes.nodes(False)}
    previous=set();following=set()
    if target not in visible:return [],[]
    rows=s.query('''SELECT live_xml FROM process_bpmn WHERE live_xml LIKE %s
        AND (process_id IS NULL OR process_id=ANY(%s::bigint[]))''',['%IMS-PROCESS-ID:'+str(target)+'%',list(visible)])
    for row in rows:
        incoming,outgoing=neighbours(row['live_xml'],target,visible)
        previous.update(incoming);following.update(outgoing)
    identifiers=previous|following
    rows=s.query('''SELECT p.id,p.code,p.live FROM ims_processes p
        WHERE p.active AND p.live IS NOT NULL AND p.id=ANY(%s::bigint[]) ORDER BY lower(p.live->>'title'),p.id''',[list(identifiers)]) if identifiers else []
    result=[]
    for row in rows:
        data=json.loads(row['live']) if isinstance(row['live'],str) else row['live']
        result.append(dict(id=row['id'],title=data['title'],code=row['code'],inputs=data.get('inputs',''),outputs=data.get('outputs',''),url=reverse('process_detail',args=[row['id']])))
    return [item for item in result if item['id'] in previous],[item for item in result if item['id'] in following]


def details(user,target,current=None):
    if current is None:
        current=next((node for node in processes.nodes(is_qmb(user),target) if node['id']==target),None)
    if current is None:raise Http404
    data=current['data']
    owner=s.query('SELECT display_name FROM users WHERE id=%s',[data['owner_id']])
    previous,following=related(target)
    return dict(title=data['title'],description=data.get('description','')[:2000],owner=owner[0]['display_name'] if owner else 'Nicht zugeordnet',
                url=reverse('process_detail',args=[target]),previous=previous,following=following,
                **{field:data.get(field,'') for field in FIELDS})
