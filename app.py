"""INSY 6500 adaptive-optics study workspace."""
from functools import partial
from pathlib import Path

import streamlit as st

from study_app.content import PAGES
from study_app.ui import render_header, render_page, render_sidebar, setup_theme


ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="MCAO Study | INSY 6500",
    page_icon=str(ROOT / "assets" / "mcao-mark.svg"),
    layout="wide",
    initial_sidebar_state=262,
)
setup_theme(ROOT)

pages = [
    st.Page(partial(render_page, page), title=page.label, icon=page.icon,
            url_path=page.slug, default=page.slug == "home")
    for page in PAGES
]
selected = st.navigation(pages, position="hidden")
render_header(ROOT)
render_sidebar(pages, selected.url_path)
selected.run()
