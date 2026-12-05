"""The parameter choices in the released November 17 study design.

Ranges, counts and scoring windows follow PARAMETER-SPACE.md and the independent
DOE audit in Glue Optics output/wfs-reconstruction-improvement-20261116/
ff-resumption/study-relaunch-20261117, checked against the production input rows.
"""
from .models import StudyComponent, StudyFigure, StudyPage, StudySection, StudyTable


PARAMETER_SPACE = StudyPage(
    "parameter-space", "Parameter space", ":material/tune:", "THE EXPERIMENT",
    "Defining the conditions we compare",
    (
        "A parameter space describes the combinations of conditions explored in a study. Here, we vary twelve inputs: six describe the atmosphere, and six describe the sensing and correction system. The purpose is to identify where MCAO offers an advantage over SCAO, where it offers little benefit, and what tradeoffs accompany the improvement.",
        "The ranges are engineering choices supported by physical screening, calibration, and targeted pilot runs. They cover different distortion strengths, locations, spatial scales, and rates of change while remaining within the numerical resolution and calibrated capabilities of the simulated bench.",
    ),
    sections=(
        StudySection(
            title="The atmospheric inputs",
            paragraphs=(
                "Total turbulence strength determines how much distortion is introduced. Profile center and width determine where that distortion is concentrated along the path. Figure 1 illustrates how changing location and spread redistributes the same total turbulence strength.",
                "Inner and outer scales describe the size of turbulent structures within the air, while advection speed describes how quickly those structures move across the beam.",
                "These parameter ranges were chosen to give each test setup a variety of conditions, from mild to strong turbulence and from distortion spread along the path to concentration in the near or far field. They also vary how quickly turbulence changes over time and how much fine detail its structure contains. The controlled optical footprint is 1.2 mm across, and the selected inner scales remain resolved by the 4 µm propagation grid.",
            ),
            figures=(
                StudyFigure(
                    after_paragraph=1,
                    number=1,
                    title="Turbulence location and spread",
                    asset="parameters/turbulence-profile.svg",
                    description="Three illustrative profiles contain the same total turbulence strength. One concentrates it nearer the transmitter, another farther along the path, and a third spreads it more broadly across the near and far regions.",
                    caption="Location and spread change the distribution along the path while total strength can remain the same.",
                ),
            ),
            components=(
                StudyComponent(
                    name="Spatial structure",
                    description="Figures 2 and 3 show simulated phase screens generated with the same random seed and turbulence strength. Changing the inner and outer scales changes the amount of fine detail. Both images use the same color scale.",
                    figures=(
                        StudyFigure(
                            after_paragraph=1,
                            number=2,
                            title="Coarser turbulence structure",
                            asset="parameters/turbulence-coarse.png",
                            description="Native turbulence phase screen with an inner scale of 0.2 mm and outer scale of 8 mm, showing broader structures.",
                            caption="Coarser structure: inner scale 0.2 mm; outer scale 8 mm.",
                        ),
                        StudyFigure(
                            after_paragraph=1,
                            number=3,
                            title="Finer turbulence structure",
                            asset="parameters/turbulence-fine.png",
                            description="Native turbulence phase screen with an inner scale of 0.1 mm and outer scale of 3 mm, showing finer structures using the same seed and strength as the coarser example.",
                            caption="Finer structure: inner scale 0.1 mm; outer scale 3 mm.",
                        ),
                    ),
                ),
                StudyComponent(
                    name="Advection",
                    description="Figure 4 shows the same turbulence pattern moving at 0.5 mm/s and 2 mm/s. The two simulations start with identical phase screens and differ only in wind speed. One second of simulation is played ten times slower to make the motion easy to see.",
                    figures=(
                        StudyFigure(
                            after_paragraph=1,
                            number=4,
                            title="Slow and fast turbulence advection",
                            asset="parameters/advection-comparison.mp4",
                            description="Side-by-side simulations show the same phase pattern advecting across a 1.2 mm view at 0.5 mm/s on the left and 2 mm/s on the right.",
                            caption="The same phase pattern at two advection speeds, with a shared color scale.",
                            presentation="video",
                        ),
                    ),
                ),
            ),
            tables=(
                StudyTable(
                    title="Six atmospheric inputs",
                    columns=("Input", "Study range", "What it changes"),
                    rows=(
                        ("Turbulence strength, r₀", "0.4–1.6 mm", "Overall distortion. Smaller r₀ means stronger turbulence."),
                        ("Profile center", "25–85% of the path", "Where turbulence is concentrated between transmitter and receiver."),
                        ("Profile width", "6–20% of path length", "How broadly turbulence is distributed; this is the Gaussian width parameter."),
                        ("Advection speed", "0.5–2 mm/s", "How quickly the turbulence patterns move across the beam."),
                        ("Outer scale, L₀", "3–8 mm", "The size scale of the largest turbulent structures."),
                        ("Inner scale, l₀", "0.1–0.2 mm", "The scale below which very fine turbulent structure fades."),
                    ),
                ),
            ),
        ),
        StudySection(
            title="The sensing and correction inputs",
            paragraphs=(
                "The system inputs determine how much distortion can be measured and corrected, and how quickly the loop responds. DM correction rate means the rate of fresh command updates. It is always less than or equal to the WFS measurement rate.",
                "Beacon power is the power of the Gaussian source placed at each beacon plane. The far beacon uses four times the selected near-beacon power. Light arriving at the WFS also depends on propagation and the receive optics; detected photons per exposure are therefore a resulting measurement. Exposure duration remains fixed at 2 ms when the measurement rate changes.",
            ),
            tables=(
                StudyTable(
                    title="Six sensing and correction inputs",
                    columns=("Input", "Study levels or range", "What it changes"),
                    rows=(
                        ("Controller gain", "0.10–0.20", "The size of each correction step."),
                        ("Command delay", "Requested: 2–6 ms; applied: 4 or 6 ms", "How long an issued command waits before reaching the mirror. Application occurs on the 2 ms service grid."),
                        ("WFS measurement rate", "100, 250, or 500 Hz", "How frequently a new wavefront measurement is available."),
                        ("DM correction rate", "100, 250, or 500 Hz", "How frequently the controller produces a fresh correction, subject to the WFS rate."),
                        ("Beacon-plane source power", "Near: approximately 1.45 or 2.91 nW; far: 4× near", "Measurement illumination. Each power level has its own measured calibration."),
                        ("DM actuator grid", "5 × 5 or 6 × 6 per mirror", "Spatial correction capability: 25 or 36 actuators per mirror. SCAO and MCAO use the same grid size in each matched pair."),
                    ),
                ),
            ),
        ),
        StudySection(
            title="How the combinations were selected",
            paragraphs=(
                "Evaluating every possible combination would quickly become impractical. Latin-hypercube sampling spreads the selected settings across each continuous input range without requiring a full grid. Strength, advection, inner scale, and outer scale are sampled on logarithmic scales; center, width, gain, and requested delay are sampled on linear scales. This gives coverage across proportional changes as well as absolute changes.",
                "The design contains 234 broad samples, 84 additional samples focused on stronger turbulence near the middle of the path, and six fixed anchor settings. The focused samples use r₀ of 0.4–0.7 mm and profile centers at 40–60% of the path, where physical reasoning and the pilots indicated useful MCAO comparisons. Rates and power levels are assigned across the design subject to valid combinations. This extra coverage helps characterize that region; its share of the dataset does not describe how common those conditions are in nature.",
                "Each of the 324 settings is repeated with four seeded turbulence realizations. The 5 × 5 mirror grid is evaluated across all settings; an outcome-independent half is also evaluated with the 6 × 6 grid. The design produces 5,184 simulations and 1,944 matched MCAO/SCAO comparisons.",
                "Matched runs share the same atmosphere, and an uncorrected baseline can be reused for both mirror-grid comparisons. Repeated timestamps within one simulation are related time-series measurements. These runs cover 1,296 distinct atmosphere realizations; simulations sharing one atmosphere remain paired observations.",
            ),
        ),
    ),
)
