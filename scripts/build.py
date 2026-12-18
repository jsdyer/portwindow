#!/usr/bin/env python3
"""Build a browser tool using Python's standard library; no network required."""
from html import escape
import json
import hashlib
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit

from search_metadata import add_search_metadata
from refresh import capture_status, validate_public

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def metadata(root=ROOT):
    tool = json.loads((root / "tool.json").read_text(encoding="utf-8"))
    required = {"id", "title", "description", "category", "tags", "icon", "url", "source", "hosting", "access", "data_info"}
    if not isinstance(tool, dict) or set(tool) != required:
        raise ValueError("tool.json has missing or unknown fields")
    for key in required - {"tags", "data_info"}:
        if not isinstance(tool[key], str) or not tool[key].strip():
            raise ValueError(f"tool.json: {key} must be a nonempty string")
    if not SLUG.fullmatch(tool["id"]) or tool["url"] != f'/{tool["id"]}/' or tool["hosting"] != "project":
        raise ValueError("Use a lowercase tool ID, matching /id/ URL and project hosting")
    if not isinstance(tool["tags"], list) or not all(isinstance(t, str) and t.strip() for t in tool["tags"]):
        raise ValueError("tags must be an array of nonempty strings")
    if tool["access"] != "browser":
        raise ValueError("This starter produces an immediately usable browser tool; use access: browser")
    info = tool["data_info"]
    if (not isinstance(info, dict) or info.get("mode") not in ("snapshot", "live", "local", "reference", "mixed")
            or not isinstance(info.get("detail"), str) or not info["detail"].strip()):
        raise ValueError("Describe the tool's inputs for its homepage card in data_info")
    guide = (root / "README.md").read_text(encoding="utf-8")
    begin, end = "<!-- coolcode:guide -->", "<!-- /coolcode:guide -->"
    if guide.count(begin) != 1 or guide.count(end) != 1 or not guide.partition(begin)[2].partition(end)[0].strip() or guide.index(begin) > guide.index(end):
        raise ValueError("Include a practical README note between the coolcode:guide markers")
    source = urlsplit(tool["source"])
    if source.scheme != "https" or not source.hostname or source.username is not None or any(c.isspace() for c in tool["source"]) or "\\" in tool["source"]:
        raise ValueError("source must be an HTTPS URL without credentials or whitespace")
    return tool


def version_assets(stage):
    """Give the whole local asset graph one deterministic cache version."""
    digest = hashlib.sha256()
    for path in sorted(stage.rglob("*")):
        if path.is_file():
            digest.update(path.relative_to(stage).as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
    version = digest.hexdigest()[:16]

    def local_reference(match):
        quote, relative = match.group(1), match.group(2)
        target = path.parent / relative
        if target.is_file() and target.suffix in {".mjs", ".css", ".json"}:
            return f"{quote}{relative}?v={version}{quote}"
        return match.group(0)

    # Version imports and config fetches together, so an updated app never imports
    # a still-fresh cached module from the previous release.
    references = re.compile(r"([\"'])(\.\.?/[^\"'?]+)\1")
    for path in [*stage.rglob("*.html"), *stage.rglob("*.mjs")]:
        path.write_text(references.sub(local_reference, path.read_text(encoding="utf-8")), encoding="utf-8")
    return version


def write_port_feeds(stage, capture):
    """Publish a small, dated schedule for each port, including unavailable ones."""
    directory = stage / 'data' / 'ports'
    directory.mkdir(exist_ok=True)
    for port in capture['ports']:
        code = port['code']
        if not re.fullmatch(r'[A-Za-z0-9_-]+', code):
            raise ValueError('Invalid port code for export')
        fields = ('code', 'name', 'timezone', 'season', 'status', 'checked_at', 'attempted_at',
                  'availability_checked_at', 'url', 'count')
        summary = {key: port.get(key) for key in fields}
        for key in ('check_outcome', 'message', 'previous_notice'):
            if port.get(key):
                summary[key] = port[key]
        summary['calls'] = [
            {key: call.get(key) for key in ('date', 'ship', 'arrival', 'departure', 'departure_at')}
            for call in capture['calls'] if call['port'] == code
        ]
        (directory / (code + '.json')).write_text(
            json.dumps(summary, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


def build(root=ROOT):
    tool = metadata(root)
    raw = (root / 'web/data/index.json').read_bytes()
    capture = validate_public(json.loads(raw))
    status = json.loads((root / 'web/data/status.json').read_text())
    if status != capture_status(capture, raw):
        raise ValueError('Schedule capture and status probe disagree')
    output = root / "dist"
    if output.is_symlink():
        raise ValueError("dist must not be a symlink")
    web = root / "web"
    if web.is_symlink() or any(p.is_symlink() for p in web.rglob("*")):
        raise ValueError("web/ must not contain symlinks")
    with tempfile.TemporaryDirectory(prefix="coolcode-tool-") as temporary:
        stage = Path(temporary) / "site"
        shutil.copytree(web, stage)
        index = stage / "index.html"
        page = index.read_text(encoding="utf-8")
        for token, key in {"TITLE": "title", "DESCRIPTION": "description", "TOOL_ID": "id", "SOURCE_URL": "source"}.items():
            placeholder = "{{" + token + "}}"
            if placeholder not in page:
                raise ValueError(f"Missing template placeholder: {placeholder}")
            page = page.replace(placeholder, escape(tool[key], quote=True))
        slug = tool["id"]
        on_coolcode = (
            slug != "coolcode-tool-template"
            and tool["source"].rstrip("/") == f"https://github.com/jsdyer/{slug}"
        )
        reporting = {
            "{{VISIT_COUNTER}}": '<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>',
            "{{ISSUE_LINK}}": f'<a href="https://coolcode.ca/report/?tool={slug}" referrerpolicy="no-referrer">Report an issue</a>',
        }
        for placeholder, markup in reporting.items():
            if placeholder not in page:
                raise ValueError(f"Missing template placeholder: {placeholder}")
            page = page.replace(placeholder, markup if on_coolcode else "")
        if re.search(r"\{\{[A-Z_]+\}\}", page):
            raise ValueError("Unresolved template placeholder in web/index.html")
        page = add_search_metadata(page, tool)
        index.write_text(page, encoding="utf-8")
        fees = stage / "cruise-ship-pilotage-fees/index.html"
        html = fees.read_text(encoding="utf-8")
        for token, markup in reporting.items():
            html = html.replace(token, markup if on_coolcode else "")
        fees.write_text(html, encoding="utf-8")
        write_port_feeds(stage, capture)
        version_assets(stage)
        (stage / ".nojekyll").touch()
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Built dist/ for {tool["id"]}')


if __name__ == "__main__":
    try:
        build()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Build failed: {exc}")
