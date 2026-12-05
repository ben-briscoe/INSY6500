"""Read the delivered analysis notebook inside the study dashboard."""
from pathlib import Path

import streamlit as st

from tools.export_notebook_view import export_notebook, notebook_view_is_current

from .models import StudyNotebook


def render_notebooks(notebooks: tuple[StudyNotebook, ...], root: Path) -> None:
    selected = notebooks[0]
    with st.container(key="study-notebook-reader"):
        st.html(
            '<section class="study-page study-section" aria-labelledby="analysis-notebooks">'
            '<h2 id="analysis-notebooks">Exploratory data analysis</h2>'
            '<div class="page-copy"><p>The notebook below contains the analysis and its findings. '
            'Expand a Python cell to inspect it, or download the notebook and CSV '
            'to run the same analysis in Google Colab.</p></div></section>'
        )
        notebook_download, data_download = st.columns(2)
        with notebook_download:
            st.download_button(
                "Download notebook",
                (root / selected.source).read_bytes(),
                file_name=Path(selected.source).name, mime="application/x-ipynb+json",
                on_click="ignore", icon=":material/download:", width="stretch",
            )
        with data_download:
            st.download_button(
                "Download dataset CSV",
                (root / "data/mcao_study.csv").read_bytes(),
                file_name="mcao_study.csv", mime="text/csv",
                on_click="ignore", icon=":material/download:", width="stretch",
            )

        source = root / selected.source
        document = root / selected.document
        if not notebook_view_is_current(source, document):
            export_notebook(source, document)
        st.iframe(
            document, height="content", tab_index=0,
            alt=f"{selected.title}: Python cells and their saved analysis results",
        )
