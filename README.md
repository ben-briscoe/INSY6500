# INSY 6500 — MCAO Study

Ben Briscoe · Modern Tools for Data Analysis and Modeling

This project compares multi-conjugate adaptive optics (MCAO) with conventional
single-conjugate adaptive optics (SCAO).

## Contents

- **Dashboard:** `app.py`, `study_app/`, `assets/`, and `static/` contain the pages, images, and videos.
- **Analysis:** `notebooks/observations.ipynb` analyzes the 5,184 runs in `data/mcao_study.csv`.
- **Cameo models:** `cameo/` contains GlueCore, GlueModels, GlueOptics, and AdaptiveOpticsStudy.
- **Plugin source:** `tools/cameo_glue/` and `tools/cameo_glue_bridge/` contain the Java plugins and supporting code for exporting configurations and managing simulation campaigns.

## Run the dashboard

With Python 3.11 or newer, run from this folder:

```bash
python -m pip install -r requirements.txt -r requirements-analysis.txt
python -m streamlit run app.py
```

Open the address printed in the terminal.

## Run the analysis

Open `notebooks/observations.ipynb` in Google Colab, upload `data/mcao_study.csv`
using the Files panel, and run the cells in order. The notebook expects
`mcao_study.csv` in its working folder.

## Open the models

Import the `.mdszip` files into Cameo 2026x Refresh1 with SysML v2 support.
The library chain is GlueCore → GlueModels → GlueOptics → AdaptiveOpticsStudy.

Plugin build instructions are in [tools/PLUGINS.md](tools/PLUGINS.md).
Running new simulations would require native Glue/Glue Optics installation
and access to our HPC cluster. Those are not either government-owned or Radiance proprietary and not included in this distribution.
