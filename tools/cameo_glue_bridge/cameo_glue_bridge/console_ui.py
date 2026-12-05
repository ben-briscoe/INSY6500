"""Local-only static console assets. No web files are required on compute nodes."""
from pathlib import Path

_WEB = Path(__file__).with_name('web')
_ASSETS = {
    'theme.css': 'text/css',
    'app.js': 'text/javascript',
    'connection.js': 'text/javascript',
    'api.js': 'text/javascript',
    'state.js': 'text/javascript',
    'dom.js': 'text/javascript',
    'workspace.js': 'text/javascript',
    'layouts.js': 'text/javascript',
    'study.js': 'text/javascript',
    'execution.js': 'text/javascript',
    'campaigns.js': 'text/javascript',
    'retrieval.js': 'text/javascript',
}


def render_html(nonce=None):
    """Read the current frontend on request, independently of worker imports."""
    return (_WEB / 'index.html').read_text(encoding='utf-8')


def load_asset(name):
    """Return only a flat, explicitly admitted local frontend asset."""
    if name not in _ASSETS:
        return None
    path = _WEB / name
    if not path.is_file() or path.is_symlink():
        return None
    return path.read_bytes(), _ASSETS[name]
