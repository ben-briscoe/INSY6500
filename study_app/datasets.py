"""Describe the simulation outputs and the single delivered analysis dataset."""
import csv
from pathlib import Path

from .models import StudyPage, StudySection, StudyTable


def _matched_pair_count() -> int:
    pairs = {"mcao": set(), "scao": set()}
    dataset = Path(__file__).resolve().parent.parent / "data/mcao_study.csv"
    with dataset.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["layout"] in pairs and row["pair_id"]:
                pairs[row["layout"]].add(row["pair_id"])
    return len(pairs["mcao"] & pairs["scao"])


MATCHED_PAIRS = _matched_pair_count()


DATASETS = StudyPage(
    "datasets", "Datasets", ":material/table_chart:", "", "", (),
    sections=(
        StudySection(
            title="What each simulation records",
            paragraphs=(
                "Each modeled component declares attributes that are recorded at each simulation timestep. These values are written to model-specific CSV files, supporting assessment of performance over time. For example, control algorithms can be compared in terms of response speed and correction stability. This level of temporal detail exceeds the granularity required for the INSY-6500 EDA.",
                "Additional recording models do not represent physical components and can be inserted solely to capture the full field values: magnitude and phase for each pixel of the 2D grid. These recordings are not required for this EDA and impose substantial computational and storage demands, even in compressed binary format. Field recordings were therefore limited to selected cases used to create the videos shown in this dashboard.",
            ),
        ),
        StudySection(
            title="Creating the delivered dataset",
            paragraphs=(
                "To produce a dataset suited to the assignment's EDA, a scripted process evaluates each simulation run's time history and computes performance metrics. The resulting tabular dataset contains a run ID, seeded repetition, configuration type, the parameters varied in the study, start and end times of the scoring interval, and the performance metrics. Each row describes a point in the parameter space and one configuration's measured performance. Matched uncorrected runs provide the baseline for comparison.",
            ),
            tables=(
                StudyTable(
                    "Case-row contents",
                    ("Column group", "Contents"),
                    (
                        ("Atmospheric inputs", "Turbulence strength, profile center, profile width, advection speed, outer scale, and inner scale."),
                        ("Sensing and correction inputs", "Controller gain, command delay, WFS rate, DM rate, beacon source power, and DM actuator grid."),
                        ("Case identity", "Run ID and seeded repetition."),
                        ("Configuration type", "SCAO, MCAO, or the uncorrected baseline."),
                        ("Measurement interval", "Start and end times of the scoring window."),
                        ("Performance", "Field similarity, captured power, and beam radius."),
                    ),
                ),
            ),
        ),
        StudySection(
            title="",
            paragraphs=(
                "Measurements are summarized over each case's scoring interval, with identical intervals used for matched configurations. Field similarity and captured power are averaged, while the beam-radius calculation gives greater weight to brighter measurements. The resulting three metrics characterize each case's performance.",
            ),
            tables=(
                StudyTable(
                    "Three primary-beam metrics",
                    ("Metric", "Meaning", "Preferred direction"),
                    (
                        ("Field similarity (%)", "Amplitude and phase agreement with the undistorted beam at the receiver, averaged over time.", "Higher: closer to the undistorted field."),
                        ("Captured power (%)", "Average power inside the centered 1 mm square, as a percentage of launched power.", "Higher: more power reaches that area."),
                        ("Beam radius (µm)", "Power-weighted RMS distance from the intended beam axis; includes both spreading and movement away from the center.", "Lower: light stays closer to the intended axis."),
                    ),
                ),
            ),
        ),
        StudySection(
            title="The delivered files",
            paragraphs=(
                "The submission contains one CSV file, mcao_study.csv, and one analysis notebook, observations.ipynb. The CSV contains the final case rows. The notebook reads that file directly and compares MCAO and SCAO runs with the same input conditions and turbulence realization.",
                f"The analysis includes {MATCHED_PAIRS:,} matched MCAO/SCAO comparisons. Four seeded repetitions are averaged for each parameter setting and mirror grid before comparing broader patterns. The corrected-focus demonstrations remain separate from this dataset.",
                "The notebook examines which varied inputs are most strongly associated with performance changes, which conditions show the largest MCAO gains in field similarity, and whether those gains also produce a smaller spot. Each observation introduces the analysis, shows the Python code and figure, and ends with a finding calculated from the data.",
                "The [Observations](/observations) page displays the notebook and provides both files for download. They can be opened together in Google Colab without a separate data-preparation notebook.",
            ),
        ),
    ),
)
