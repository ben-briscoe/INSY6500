"""Shared Streamlit shell and page presentation."""
from base64 import b64encode
from html import escape
from mimetypes import guess_type
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote

import streamlit as st

from .models import StudyComponent, StudyFigure, StudyPage, StudySection, StudyTable
from .notebook_view import render_notebooks


def setup_theme(root: Path) -> None:
    st.html(f"<style>{(root / 'assets' / 'workspace.css').read_text()}</style>")


def render_header(root: Path) -> None:
    mark = b64encode((root / "assets" / "mcao-mark.svg").read_bytes()).decode("ascii")
    st.html(
        '<header class="study-banner" aria-label="MCAO study">'
        '<div class="study-brand-mark">'
        f'<img src="data:image/svg+xml;base64,{mark}" alt="MCAO wavefront correction"></div>'
        '<div class="study-brand-copy"><div class="study-brand-title">MCAO Study</div>'
        '<div class="study-brand-subtitle">Multi-conjugate adaptive optics</div></div>'
        '<div class="banner-context">'
        '<span class="banner-course">INSY-6500: Modern Tools for Data Analysis and Modeling</span>'
        '<div class="banner-meta"><span class="banner-author">Ben Briscoe</span>'
        '</div></div></header>'
    )


def render_sidebar(pages: list, active_path: str) -> None:
    with st.sidebar:
        with st.container(key="study-navigation"):
            for page in pages:
                key = "active-page" if page.url_path == active_path else "nav-" + page.url_path
                with st.container(key=key):
                    st.page_link(page, label=page.title, icon=page.icon, width="stretch")
        st.html(
            '<div class="rail-footer"><span>INSY 6500</span>'
            '<p>Auburn University</p></div>'
        )


def _render_figure(figure: StudyFigure) -> str:
    root = Path(__file__).resolve().parent.parent
    if figure.presentation == "video":
        asset = root / "static" / figure.asset
        base = st.get_option("server.baseUrlPath").strip("/")
        prefix = f"/{base}/app/static/" if base else "/app/static/"
        relative = PurePosixPath(figure.asset)

        def media_url(path: PurePosixPath) -> str:
            local = root / 'static' / path
            version = f'?v={local.stat().st_mtime_ns:x}' if local.is_file() else ''
            return f'{prefix}{quote(str(path), safe="/")}{version}'

        sources = [(relative, "video/mp4")]
        if asset.with_suffix(".webm").is_file():
            sources.append((relative.with_suffix(".webm"), "video/webm"))
        source_tags = "".join(
            f'<source src="{media_url(path)}" type="{kind}">'
            for path, kind in sources
        )
        poster = (
            f'poster="{media_url(relative.with_suffix(".png"))}" '
            if asset.with_suffix('.png').is_file() else ''
        )
        image = (
            f'<video class="study-figure-image" controls autoplay loop muted playsinline preload="metadata" '
            f'{poster}'
            f'aria-label="{escape(figure.description, quote=True)}">'
            f'{source_tags}'
            'Your browser does not support embedded video.</video>'
        )
    else:
        asset = root / "assets" / figure.asset
        encoded = b64encode(asset.read_bytes()).decode("ascii")
        media_type = guess_type(asset.name)[0] or "application/octet-stream"
        image = (
            f'<img class="study-figure-image" src="data:{media_type};base64,{encoded}" '
            f'alt="{escape(figure.description, quote=True)}" title="{escape(figure.title, quote=True)}">'
        )
    if figure.presentation == "cameo":
        image = (
            '<details class="diagram-zoom"><summary>'
            f'{image}<span class="diagram-expand">Expand diagram</span>'
            '<span class="diagram-collapse">Collapse diagram</span></summary>'
            f'<div class="diagram-full-size">{image}</div></details>'
        )
    wide = ' study-figure-wide' if figure.wide else ''
    return (
        f'<figure class="study-figure study-figure-{escape(figure.presentation, quote=True)}{wide}" '
        f'aria-labelledby="figure-{figure.number}-caption">'
        f'{image}'
        f'<figcaption id="figure-{figure.number}-caption">'
        f'Figure {figure.number}. {escape(figure.caption)}</figcaption></figure>'
    )


def _inline_text(text: str) -> str:
    """Render local navigation links while escaping all other text."""
    return re.sub(
        r"\[([^\[\]\n]+)\]\((/[A-Za-z0-9/_#-]+)\)",
        lambda match: f'<a href="{match[2]}">{match[1]}</a>',
        escape(text),
    )


def _paragraph_blocks(paragraphs: tuple[str, ...], figures: tuple[StudyFigure, ...]) -> str:
    blocks = []
    for index, text in enumerate(paragraphs, start=1):
        blocks.append(f"<p>{_inline_text(text)}</p>")
        blocks.extend(
            _render_figure(figure)
            for figure in figures if figure.after_paragraph == index
        )
    return "".join(blocks)


def _render_component(component: StudyComponent) -> str:
    figures = "".join(_render_figure(figure) for figure in component.figures)
    gallery_class = "component-figures"
    if len(component.figures) == 1:
        gallery_class += " component-figures-single"
    elif component.figures and all(f.presentation != "photo" for f in component.figures):
        gallery_class += " component-figures-equal"
    gallery = f'<div class="{gallery_class}">{figures}</div>' if figures else ""
    return (
        '<div class="study-component"><div class="component-copy">'
        f'<h3>{escape(component.name)}</h3><p>{escape(component.description)}</p>'
        f'</div>{gallery}</div>'
    )


def _render_table(table: StudyTable) -> str:
    headings = "".join(f'<th scope="col">{escape(column)}</th>' for column in table.columns)
    rows = "".join(
        "<tr>" + "".join(f"<td>{escape(value)}</td>" for value in row) + "</tr>"
        for row in table.rows
    )
    note = f'<p class="table-note">{escape(table.note)}</p>' if table.note else ""
    return (
        '<div class="study-table-scroll" role="region" '
        f'aria-label="{escape(table.title, quote=True)}" tabindex="0">'
        f'<table class="study-table"><caption>{escape(table.title)}</caption>'
        f'<thead><tr>{headings}</tr></thead><tbody>{rows}</tbody></table></div>{note}'
    )


def _render_section(section: StudySection) -> str:
    components = "".join(_render_component(item) for item in section.components)
    tables = "".join(_render_table(table) for table in section.tables)
    heading = f'<h2>{escape(section.title)}</h2>' if section.title else ""
    return (
        f'<section class="study-section">{heading}'
        f'{_paragraph_blocks(section.paragraphs, section.figures)}'
        f'{components}{tables}</section>'
    )


def render_page(page: StudyPage) -> None:
    sections = "".join(_render_section(section) for section in page.sections)
    eyebrow = f'<p class="page-eyebrow">{escape(page.eyebrow)}</p>' if page.eyebrow else ""
    heading = (
        f'<h1 id="page-title">{escape(page.title)}</h1>'
        '<div class="page-rule"><span></span></div>'
        if page.title else ""
    )
    label = 'aria-labelledby="page-title"' if page.title else f'aria-label="{escape(page.label, quote=True)}"'
    st.html(
        f'<section class="study-page study-page-{escape(page.slug, quote=True)}" {label}>'
        f'{eyebrow}{heading}'
        f'<div class="page-copy">{_paragraph_blocks(page.paragraphs, page.figures)}'
        f'{sections}</div></section>'
    )
    if page.notebooks:
        render_notebooks(page.notebooks, Path(__file__).resolve().parent.parent)
