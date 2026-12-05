"""Export saved notebook prose and outputs as a self-contained, read-only page.

Run after saving/executing the analysis notebooks:
    python tools/export_notebook_view.py

This intentionally small renderer supports the Markdown used in the course
notebooks, PNG figures, HTML tables, and text outputs. It uses only the standard
library, never executes cells, and leaves the original Colab-compatible files
unchanged. Python source remains available in collapsed native details elements.
"""

import argparse
import base64
import binascii
import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parent.parent
RENDERER_VERSION = "3"
DEFAULT_NOTEBOOKS = (ROOT / "notebooks/observations.ipynb",)

STYLE = """
:root { color-scheme: dark; --bg:#071a33; --panel:#0d2746; --ink:#eaf7ff;
  --muted:#9fb6ca; --line:#254765; --accent:#55d0ff; }
* { box-sizing:border-box; }
html { scroll-behavior:smooth; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.7 'Segoe UI',Arial,sans-serif; overflow-wrap:anywhere; }
main { max-width:1040px; margin:auto; padding:24px 28px 48px; }
a { color:var(--accent); }
a:hover { text-decoration:underline; }
a:focus-visible,summary:focus-visible { outline:2px solid var(--accent); outline-offset:4px; }
h1,h2,h3,h4,h5,h6 { color:var(--ink); line-height:1.3; scroll-margin-top:20px; }
h1 { font-size:30px; margin:28px 0 12px; letter-spacing:-.02em; }
h2 { font-size:23px; margin:42px 0 12px; padding-top:22px; border-top:1px solid var(--line); }
h3 { font-size:19px; }
p { margin:12px 0; }
ul,ol { padding-left:24px; }
li { padding:2px 0; }
blockquote { border-left:3px solid var(--accent); margin:18px 0; padding:0 18px; color:var(--muted); }
code,pre { font-family:Consolas,'DejaVu Sans Mono',monospace; font-size:13px; }
code { color:#b9eaff; background:#102d4d; padding:2px 4px; border-radius:3px; }
pre { white-space:pre; overflow:auto; margin:0; padding:14px 16px; line-height:1.6;
  background:#06162b; border-radius:5px; }
pre code { padding:0; background:transparent; color:var(--ink); }
details { margin:16px 0; border:1px solid var(--line); border-radius:6px; background:var(--panel); }
summary { cursor:pointer; padding:9px 13px; color:var(--muted); font-size:14px; }
details[open] summary { border-bottom:1px solid var(--line); }
.contents ul { margin:10px 14px 16px; }
.contents a { font-size:14px; }
.outputs { display:grid; gap:14px; margin:12px 0 22px; }
.table-wrap { overflow:auto; border:1px solid var(--line); border-radius:6px; }
table { border-collapse:collapse; font-size:13px; width:100%; background:var(--bg); }
th,td { text-align:right; padding:9px 12px; border-bottom:1px solid var(--line); white-space:nowrap; }
thead th { background:var(--panel); color:#c8e7fa; font-weight:600; }
tbody th { color:#b5cede; font-weight:500; }
tbody tr:last-child td,tbody tr:last-child th { border-bottom:0; }
tbody tr:nth-child(even) { background:#0a203a; }
.table-wrap p { padding:0 12px; color:var(--muted); font-size:13px; }
figure { margin:0; padding:10px; background:white; border-radius:6px; }
figure img { display:block; width:100%; height:auto; }
.empty { color:var(--muted); font-size:13px; }
footer { border-top:1px solid var(--line); padding-top:18px; margin-top:36px;
  color:var(--muted); font-size:12px; }
@media(max-width:600px) { main { padding:16px 14px 32px; } h1 { font-size:25px; }
  h2 { font-size:21px; } body { font-size:15px; } }
@media(prefers-reduced-motion:reduce) { html { scroll-behavior:auto; } }
"""


def as_text(value):
    """Notebook strings may be saved as one string or as a list of lines."""
    return "".join(value) if isinstance(value, list) else str(value or "")


def inline_markdown(text):
    """Escape text and render the inline notation used by these notebooks."""
    token = re.compile(r"(`[^`\n]+`|\*\*[^*\n]+\*\*|\*[^*\n]+\*|\[[^]\n]+\]\([^\s)]+\))")
    parts = []
    for piece in token.split(text):
        if piece.startswith("`") and piece.endswith("`"):
            parts.append("<code>" + escape(piece[1:-1]) + "</code>")
        elif piece.startswith("**") and piece.endswith("**"):
            parts.append("<strong>" + escape(piece[2:-2]) + "</strong>")
        elif piece.startswith("*") and piece.endswith("*"):
            parts.append("<em>" + escape(piece[1:-1]) + "</em>")
        elif match := re.fullmatch(r"\[([^]]+)\]\(([^\s)]+)\)", piece):
            label, href = match.groups()
            if href.startswith("#"):
                parts.append(f'<a href="{escape(href, quote=True)}">{escape(label)}</a>')
            elif href.startswith("/") and not href.startswith("//"):
                parts.append(f'<a href="{escape(href, quote=True)}" target="_blank" data-app-page="true">{escape(label)}</a>')
            else:
                parts.append(escape(label))
        else:
            parts.append(escape(piece))
    return "".join(parts)


def markdown(source, cell_index, headings):
    """Render headings, paragraphs, lists, block quotes, and fenced code."""
    result, paragraph, listing, fenced = [], [], None, None

    def flush():
        if paragraph:
            result.append("<p>" + inline_markdown(" ".join(paragraph)) + "</p>")
            paragraph.clear()

    def close_list():
        nonlocal listing
        if listing:
            result.append(f"</{listing}>")
            listing = None

    for line_index, line in enumerate(source.splitlines()):
        if line.startswith("```"):
            flush()
            close_list()
            if fenced is None:
                fenced = []
            else:
                result.append("<pre><code>" + escape("\n".join(fenced)) + "</code></pre>")
                fenced = None
            continue
        if fenced is not None:
            fenced.append(line)
            continue
        if not line.strip():
            flush()
            close_list()
            continue
        if match := re.match(r"^(#{1,6})\s+(.+)$", line):
            flush()
            close_list()
            level, title = len(match[1]), match[2]
            anchor = f"section-{cell_index}-{line_index}"
            if level <= 2:
                headings.append((anchor, title, level))
            result.append(f'<h{level} id="{anchor}">{inline_markdown(title)}</h{level}>')
            continue
        if match := re.match(r"^\s*(?:([-*])|\d+\.)\s+(.+)$", line):
            flush()
            kind = "ul" if match[1] else "ol"
            if listing != kind:
                close_list()
                result.append(f"<{kind}>")
                listing = kind
            result.append("<li>" + inline_markdown(match[2]) + "</li>")
            continue
        close_list()
        if line.startswith("> "):
            flush()
            result.append("<blockquote>" + inline_markdown(line[2:]) + "</blockquote>")
        elif re.fullmatch(r"\s*(?:---+|\*\*\*+)\s*", line):
            flush()
            result.append("<hr>")
        else:
            paragraph.append(line.strip())
    flush()
    close_list()
    if fenced is not None:
        result.append("<pre><code>" + escape("\n".join(fenced)) + "</code></pre>")
    return "\n".join(result)


class TableHTML(HTMLParser):
    """Retain saved table formatting without scripts, styles, or active content."""

    ALLOWED = {"div", "span", "p", "table", "thead", "tbody", "tfoot", "tr", "th", "td",
               "caption", "br", "strong", "b", "em", "i", "pre", "code", "ul", "ol", "li"}
    OMIT = {"script", "style", "iframe", "object", "svg", "math"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.omitted = []

    def handle_starttag(self, tag, attrs):
        if tag in self.OMIT:
            self.omitted.append(tag)
        if self.omitted or tag not in self.ALLOWED:
            return
        safe_attrs = ""
        for key, value in attrs:
            if tag in {"td", "th"} and key in {"colspan", "rowspan"} and value and value.isdigit():
                safe_attrs += f' {key}="{int(value)}"'
        self.parts.append(f"<{tag}{safe_attrs}>")

    def handle_endtag(self, tag):
        if self.omitted:
            if self.omitted[-1] == tag:
                self.omitted.pop()
            return
        if tag in self.ALLOWED and tag != "br":
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.omitted:
            self.parts.append(escape(data))


def render_output(output, label):
    if output.get("output_type") == "stream":
        return "<pre>" + escape(as_text(output.get("text"))) + "</pre>"
    if output.get("output_type") == "error":
        message = f"{output.get('ename', 'Error')}: {output.get('evalue', '')}"
        return '<pre role="note">' + escape(message) + "</pre>"
    data = output.get("data", {})
    if "image/png" in data:
        encoded = "".join(as_text(data["image/png"]).split())
        try:
            png = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError(f"Invalid saved PNG in {label}") from exc
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid saved PNG in {label}")
        return f'<figure><img src="data:image/png;base64,{encoded}" alt="Saved notebook figure — {escape(label, quote=True)}" loading="lazy"></figure>'
    if "text/html" in data:
        table = TableHTML()
        table.feed(as_text(data["text/html"]))
        table.close()
        html = "".join(table.parts)
        if "<table>" in html:
            return '<div class="table-wrap">' + html + "</div>"
    if "text/plain" in data:
        return "<pre>" + escape(as_text(data["text/plain"])) + "</pre>"
    return '<p class="empty">This output type is available in the downloaded notebook.</p>'


def render_notebook(path: Path) -> str:
    """Build HTML from saved cells and outputs; do not import the analysis code."""
    path = Path(path)
    source = path.read_bytes()
    notebook = json.loads(source)
    if notebook.get("nbformat") != 4:
        raise ValueError(f"Expected notebook format 4: {path}")
    body, headings = [], []
    current_section = path.stem.replace("_", " ")
    for index, cell in enumerate(notebook["cells"]):
        text = as_text(cell.get("source"))
        if cell["cell_type"] == "markdown":
            previous_count = len(headings)
            body.append('<section class="markdown-cell">' + markdown(text, index, headings) + "</section>")
            if len(headings) > previous_count:
                current_section = headings[-1][1]
        elif cell["cell_type"] == "code":
            count = cell.get("execution_count")
            label = f"Show Python · cell {count}" if count is not None else "Show Python"
            body.append(f'<section class="code-cell"><details><summary>{label}</summary><pre><code>{escape(text)}</code></pre></details>')
            outputs = [render_output(output, current_section) for output in cell.get("outputs", [])]
            if outputs:
                body.append('<div class="outputs">' + "\n".join(outputs) + "</div>")
            else:
                body.append('<p class="empty">No output saved for this cell.</p>')
            body.append("</section>")
        else:
            body.append("<pre>" + escape(text) + "</pre>")
    title = headings[0][1] if headings else path.stem.replace("_", " ")
    jump_links = "".join(f'<li><a href="#{anchor}">{inline_markdown(label)}</a></li>'
                         for anchor, label, level in headings if level == 2)
    contents = f'<details class="contents"><summary>Jump to a section</summary><ul>{jump_links}</ul></details>' if jump_links else ""
    digest = hashlib.sha256(source).hexdigest()
    filename = escape(path.name, quote=True)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="notebook-sha256" content="{digest}">
<meta name="notebook-renderer-version" content="{RENDERER_VERSION}">
<title>{escape(title)}</title><style>{STYLE}</style></head><body><main>
{contents}
{''.join(body)}
<footer>Source: {filename} · Saved outputs are shown without running code.</footer>
</main><script>
document.addEventListener("click", event => {{
  const link = event.target.closest("a[data-app-page]");
  if (!link || window.parent === window) return;
  const page = [...window.parent.document.querySelectorAll("a")]
    .find(item => new URL(item.href).pathname === new URL(link.getAttribute("href"), window.parent.location.href).pathname);
  if (page) {{ event.preventDefault(); page.click(); }}
}});
</script></body></html>\n"""


def notebook_view_is_current(notebook: Path, destination: Path) -> bool:
    """Compare the source bytes, including saved results, with the export hash."""
    notebook, destination = Path(notebook), Path(destination)
    if not destination.is_file():
        return False
    # The provenance metadata precedes the large embedded notebook download.
    with destination.open(encoding="utf-8") as page:
        header = page.read(2048)
    digest = hashlib.sha256(notebook.read_bytes()).hexdigest()
    return (f'<meta name="notebook-sha256" content="{digest}">' in header
            and f'<meta name="notebook-renderer-version" content="{RENDERER_VERSION}">' in header)


def export_notebook(notebook: Path, destination: Path) -> Path:
    """Refresh an HTML file from saved cells/outputs, and return its path."""
    destination = Path(destination)
    html = render_notebook(notebook)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent,
                                prefix=f".{destination.name}.", delete=False) as output:
            temporary = Path(output.name)
            output.write(html)
        temporary.replace(destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebooks", nargs="*", type=Path, help="Notebook paths (default: the delivered observations notebook)")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "static/notebooks")
    args = parser.parse_args()
    for path in args.notebooks or DEFAULT_NOTEBOOKS:
        destination = args.output_dir / f"{path.stem}.html"
        print(export_notebook(path, destination))


if __name__ == "__main__":
    main()
