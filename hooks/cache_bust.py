"""MkDocs hook: fingerprint our own CSS/JS links so browsers pick up changes.

The server lets browsers cache CSS/JS for a week. Material's own files carry a
hash in their name, ours don't (monbug.css, general.css, monbug.js...), so a
returning visitor could see stale styles after a deploy. This hook appends
?v=<first 8 hex chars of the file's SHA-256> to every link pointing at a file
under overrides/assets/styles or overrides/assets/javascripts. A file's link only
changes when its content does, so unchanged files stay cached.

Registered in mkdocs.yml under `hooks:`.
"""

import hashlib
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "overrides" / "assets"

# href="…assets/styles/x.css" or src="…assets/javascripts/x.js", not already versioned.
LINK = re.compile(r'((?:href|src)="[^"]*?assets/((?:styles|javascripts)/[^"?#]+\.(?:css|js)))"')

_cache: dict[tuple[Path, float], str] = {}


def _fingerprint(path: Path) -> str | None:
    if not path.is_file():
        return None  # e.g. Material's own (already hashed) files
    key = (path, path.stat().st_mtime)
    if key not in _cache:
        _cache[key] = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    return _cache[key]


def _bust(html: str) -> str:
    def repl(m: re.Match) -> str:
        v = _fingerprint(ASSETS / m.group(2))
        return f'{m.group(1)}?v={v}"' if v else m.group(0)

    return LINK.sub(repl, html)


def on_post_page(output, page, config):
    return _bust(output)


def on_post_template(output_content, template_name, config):
    # Covers 404.html, which is rendered as a template rather than a page.
    return _bust(output_content)
