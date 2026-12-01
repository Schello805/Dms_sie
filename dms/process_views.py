from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core import signing
from django.db import transaction
from django.urls import reverse
import hashlib
import json
from django.http import Http404
from django.shortcuts import redirect, render
from . import processes, process_demo, demo_diagrams, company_processes, demo_process_io, handbook_processes, services as s
from .form_ui import AppForm
from .audit_text import OptionalReasonField
from .policies import is_qmb, require_qmb


class ProcessForm(AppForm):
    code=forms.CharField(label='Prozesskennung',max_length=80)
    title=forms.CharField(label='Bezeichnung',max_length=300)
    process_group=forms.ChoiceField(label='Prozessgruppe',required=False,choices=[('', 'Vom übergeordneten Prozess übernehmen')]+list(processes.GROUPS.items()),help_text='Management, Kern oder Unterstützung – unabhängig von der Hierarchieebene.')
    sites=forms.CharField(label='Standorte',required=False,max_length=500,help_text='Zum Beispiel Herrieden, Ilmenau oder Oelsnitz.')
    owner_id=forms.TypedChoiceField(label='Prozessverantwortlicher',coerce=int)
    description=forms.CharField(label='Beschreibung',widget=forms.Textarea,required=False,max_length=20000,help_text='Für die Veröffentlichung erforderlich.')
    inputs=forms.CharField(label='Input – Eingaben',required=False,max_length=5000,widget=forms.Textarea(attrs={'rows':3}))
    outputs=forms.CharField(label='Output – Ergebnisse',required=False,max_length=5000,widget=forms.Textarea(attrs={'rows':3}))
    responsibilities=forms.CharField(label='Beteiligte Rollen und Zuständigkeiten',required=False,max_length=5000,widget=forms.Textarea(attrs={'rows':3}))
    resources=forms.CharField(label='Womit? – Ressourcen und Arbeitsmittel',required=False,max_length=5000,widget=forms.Textarea(attrs={'rows':3}))
    methods=forms.CharField(label='Wie? – Methoden und Vorgaben',required=False,max_length=5000,widget=forms.Textarea(attrs={'rows':3}))
    criteria=forms.CharField(label='Woran messen? – Erfolgskriterien',required=False,max_length=5000,widget=forms.Textarea(attrs={'rows':3}))
    documents=forms.TypedMultipleChoiceField(label='Verknüpfte Dokumente',coerce=int,required=False,widget=forms.SelectMultiple)
    references=forms.TypedMultipleChoiceField(label='Normanforderungen',coerce=int,required=False,widget=forms.SelectMultiple)
    active=forms.BooleanField(label='Aktiv – Deaktivieren blendet auch alle untergeordneten Prozesse aus',initial=True,required=False)
    reason=OptionalReasonField(label='Grund der Änderung',max_length=4000)

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['owner_id'].choices=[(u['id'],u['display_name']) for u in s.query('SELECT u.id,u.display_name FROM users u JOIN auth_user a ON a.id=u.auth_user_id WHERE u.active AND a.is_active ORDER BY u.display_name')]
        self.fields['documents'].choices=[(d['id'],d['number']+' · '+d['title']) for d in s.query('SELECT d.id,d.number,v.title FROM documents d JOIN LATERAL (SELECT title FROM document_versions WHERE document_id=d.id ORDER BY major DESC,minor DESC LIMIT 1) v ON true ORDER BY d.number')]
        self.fields['references'].choices=[(r['id'],r['name']+' · '+r['reference']) for r in s.query('SELECT r.id,s.name,r.reference FROM standard_references r JOIN standards s ON s.id=r.standard_id ORDER BY s.name,r.reference')]


def landscape(request,target=None):
    from . import bpmn_views
    return bpmn_views.diagram(request,target)


@login_required
def edit(request,target=None):
    require_qmb(request.user)
    all_nodes={n['id']:n for n in processes.nodes(True,target)}
    current=all_nodes.get(target) if target else None
    if target and not current:raise Http404
    try:parent_id=current['parent_id'] if current else int(request.GET['parent']) if request.GET.get('parent') else None
    except ValueError:raise Http404
    parent=all_nodes.get(parent_id) if parent_id else None
    if parent_id and (not parent or parent['level']>=processes.MAX_DEPTH):raise Http404
    initial={**current['draft'],'code':current['code'],'active':current['active']} if current else {'active':True}
    form=ProcessForm(request.POST or None,initial=initial)
    if current:form.fields['code'].disabled=True
    if request.method=='POST' and form.is_valid():
        data=dict(form.cleaned_data);code=data.pop('code');active=data.pop('active');reason=data.pop('reason')
        try:
            saved=processes.save(request.user,target,parent_id,code,data,request.POST.get('action')=='publish',active,reason)
        except ValidationError as error:form.add_error(None,error)
        else:
            messages.success(request,'Prozess veröffentlicht.' if request.POST.get('action')=='publish' else 'Arbeitsstand gespeichert. Die veröffentlichte Fassung bleibt erhalten.')
            return redirect('process_detail',target=saved)
    return render(request,'dms/process_edit.html',{'form':form,'current':current,'parent':parent,'level_label':processes.LEVELS[(parent['level']+1) if parent else 1]})


@login_required
def demo(request):
    require_qmb(request.user)
    if request.method!='POST':
        from django.http import HttpResponseNotAllowed
        return HttpResponseNotAllowed(['POST'])
    try:
        if request.POST.get('action')=='install':
            process_demo.install(request.user)
            handbook_processes.ensure(request.user)
        elif request.POST.get('action')=='handbook':
            _, count = handbook_processes.open_structure(request.user)
            messages.success(request,f'{count} Handbuch-Demoprozesse ergänzt. Neue Landkarte als Zeichenstand geöffnet; nach Prüfung veröffentlichen. Vorhandene eigene Zeichnungen bleiben erhalten.')
            return redirect(reverse('processes')+'?edit=1&structure=handbook')
        elif request.POST.get('action')=='company':
            company_processes.open_structure(request.user)
            messages.success(request,'Unternehmensstruktur als Zeichenstand geöffnet. Vorhandene Lesefassung bleibt bis zur Veröffentlichung erhalten.')
            return redirect(reverse('processes')+'?edit=1&structure=company')
        elif request.POST.get('action')=='handoffs':
            result=demo_process_io.update_existing(request.user)
            messages.success(request,f"{result['updated']} Demo-Prozesse mit Input/Output ergänzt; {result['diagrams']} Demo-Abläufe verbunden. Bestehende Angaben und eigene Zeichnungen bleiben erhalten.")
            return redirect('processes')
        elif request.POST.get('action')=='extend':
            count=process_demo.install(request.user,show=False)
            messages.success(request,f'{count} neue Industrie-Demoprozesse ergänzt. Vorhandene Inhalte und die Sichtbarkeit bleiben erhalten.')
            return redirect('processes')
        elif request.POST.get('action')=='diagrams':
            count=demo_diagrams.ensure(request.user)
            messages.success(request,f'{count} fehlende Demo-Flussdiagramme ergänzt. Vorhandene Diagramme bleiben unverändert.')
            return redirect('processes')
        elif request.POST.get('action')=='show':
            if process_demo.state()['handbook']:
                handbook_processes.ensure(request.user)
            process_demo.toggle(request.user,True)
        else:process_demo.toggle(request.user,False)
    except ValidationError as error:
        messages.error(request,'Demo konnte nicht angelegt werden: '+ '; '.join(error.messages))
    else:messages.success(request,'Demo-Prozesse sind eingeblendet.' if process_demo.state()['visible'] else 'Demo-Prozesse sind für alle ausgeblendet. Die Daten bleiben erhalten.')
    return redirect('processes')


TURTLE_SECTIONS = {
    'people': ('Wer?', ('owner_id', 'responsibilities')),
    'input': ('Input', ('inputs',)),
    'output': ('Output', ('outputs',)),
    'resources': ('Womit?', ('resources',)),
    'methods': ('Wie?', ('methods', 'documents')),
    'criteria': ('Woran messen?', ('criteria',)),
    'process': ('Prozessbeschreibung', ('title', 'description', 'process_group', 'sites')),
}


def _turtle_stamp(node):
    state = json.dumps([node['draft'], node['active'], str(node['updated_at'])], sort_keys=True)
    return hashlib.sha256(state.encode()).hexdigest()


class TurtleSectionForm(ProcessForm):
    expected = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, section, **kwargs):
        super().__init__(*args, **kwargs)
        keep = (*TURTLE_SECTIONS[section][1], 'reason', 'expected')
        self.fields = {key: self.fields[key] for key in keep}


@login_required
def turtle_edit(request, target, section):
    require_qmb(request.user)
    if section not in TURTLE_SECTIONS:
        raise Http404
    current = next((node for node in processes.nodes(True, target) if node['id'] == target), None)
    if current is None:
        raise Http404
    initial = {**current['draft'], 'expected': signing.dumps(
        {'id': target, 'stamp': _turtle_stamp(current)}, salt='turtle-edit')}
    form = TurtleSectionForm(request.POST or None, initial=initial, section=section)
    if request.method == 'POST' and form.is_valid():
        try:
            expected = signing.loads(form.cleaned_data['expected'], salt='turtle-edit', max_age=86400)
            with transaction.atomic():
                s.query("SELECT pg_advisory_xact_lock(hashtext('ims-process-tree'))")
                latest = next((node for node in processes.nodes(True, target) if node['id'] == target), None)
                if latest is None or expected != {'id': target, 'stamp': _turtle_stamp(latest)}:
                    raise ValidationError('Der Prozess wurde inzwischen geändert. Bitte neu öffnen; deine Eingaben wurden nicht gespeichert.')
                data = dict(latest['draft'])
                data.update({key: form.cleaned_data[key] for key in TURTLE_SECTIONS[section][1]})
                processes.save(request.user, target, latest['parent_id'], latest['code'], data,
                               request.POST.get('action') == 'publish', latest['active'], form.cleaned_data['reason'])
        except signing.BadSignature:
            form.add_error(None, 'Das Formular ist abgelaufen oder ungültig. Bitte neu öffnen.')
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, 'Turtle veröffentlicht.' if request.POST.get('action') == 'publish'
                             else 'Turtle-Arbeitsstand gespeichert. Die Lesefassung bleibt erhalten.')
            return redirect(reverse('process_detail', args=[target]) + '?turtle=1')
    from . import process_controls
    definitions = [item for item in process_controls.controls(request.user, target, 'kpi') if item['active']] if section == 'criteria' else []
    return render(request, 'dms/turtle_edit.html', {
        'definitions': definitions, 'form': form, 'current': current, 'section': section, 'section_title': TURTLE_SECTIONS[section][0]})
