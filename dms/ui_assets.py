"""Serve only the bundled UI assets, including on the local Gunicorn instance.

This explicit allowlist never exposes document storage or arbitrary static paths.
"""
from pathlib import Path
from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe

ASSET_ROOT = Path(__file__).resolve().parent / 'static' / 'dms'
ASSET_TYPES = {
    'bpmn-upload.js': 'text/javascript',
    'bpmn-editor.js': 'text/javascript',
    'bpmn-viewport.js': 'text/javascript',
    'bpmn-tools.js': 'text/javascript',
    'bpmn.js': 'text/javascript',
    'bpmn.css': 'text/css',
    'turtle-background.webp': 'image/webp',
    'turtle-sketch-left.webp': 'image/webp',
    'app.css': 'text/css',
    'branding.css': 'text/css',
    'workflow-ui.js': 'text/javascript',
    'app.js': 'text/javascript',
    'catalog.js': 'text/javascript',
    'catalog-state.js': 'text/javascript',
}


@require_safe
def asset(request, asset):
    content_type = ASSET_TYPES.get(asset)
    if content_type is None:
        raise Http404
    return FileResponse((ASSET_ROOT / asset).open('rb'), content_type=content_type)
