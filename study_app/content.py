"""Page copy and navigation metadata, independent of the interface."""
from .models import (StudyComponent, StudyFigure, StudyPage, StudySection, StudySource, StudyTable)
from .parameter_space import PARAMETER_SPACE
from .datasets import DATASETS
from .observations import OBSERVATIONS


def _baseline_video(number: int, after_paragraph: int) -> StudyFigure:
    return StudyFigure(
        after_paragraph=after_paragraph,
        number=number,
        title="Uncorrected propagation through turbulence",
        asset="modeling/uncorrected-propagation.mp4",
        description="Left to right: the tightly focused receiver field without turbulence, the sum of 32 atmospheric phase screens, and the resulting receiver spot with turbulence and no adaptive correction. Both receiver images use the same intensity scale.",
        caption="A focused beam without turbulence, the cumulative atmospheric phase, and the resulting uncorrected receiver spot.",
        presentation="video",
    )


PAGES = (
    StudyPage(
        "home", "Home", ":material/home:", "THE STUDY",
        "Bridging MBSE and High-Fidelity Simulation for Early Lifecycle Trades",
        (
            "All laser systems share a common challenge: as beams propagate from the point of transmission to the receiving target, they are distorted by turbulence in the atmosphere. Figure 1 illustrates this distortion during propagation.",
            "Figure 2 shows the effects of turbulence on an uncorrected beam, produced by the [simulation](/modeling-and-sim) described in the Modeling and sim section.",
            "The left panel shows what the beam should look like: a tightly focused spot that remains still. The center shows the distribution of distortion the beam passes through. You will notice it moving as the video plays, representing turbulence being carried through space by wind. Finally, the right panel shows the impacted spot responding to the moving turbulence, spreading into a weaker, moving blob.",
            "One method of overcoming this challenge is Adaptive Optics (AO). This method employs sensing techniques to estimate how much turbulence is in the beam's path, how much distortion will occur, and preemptively shape the beam such that it arrives at its destination in a concentrated spot.",
            "Multi-Conjugate AO (MCAO) is a proposed advancement over traditional AO methods that is expected to offer significant performance gains under certain conditions. This hypothesis is examined through high-fidelity Modeling, Simulation, and Analysis (MS&A). The scope extends beyond the Exploratory Data Analysis (EDA) required for the INSY 6500 course project.",
            "First, a component library model was developed using SysML v2 and diagrammed in Cameo. Also, a one-to-one set of components was developed in a simulation framework capable of meeting the computational requirements of propagation simulation. An interconnection view was created that shows a configuration of the components suitable for a low Technology Readiness Level (TRL) lab bench setup capable of demonstrating the performance of MCAO against a baseline. This will facilitate validation of the models against real-world hardware components and ultimately give credibility to any observations we make using the MS&A tools.",
            "A plugin was written that exports the interconnection view to configuration files for the high-fidelity framework. The plugin then uses those configuration files to schedule runs on a High Performance Computing (HPC) cluster, leveraging substantial CPU/GPU resources, as shown in Figure 3.",
            "Once the data was produced, an EDA was performed. The primary question driving the EDA was, \"Under what conditions and to what degree does MCAO offer improved performance over traditional AO methods?\"",
        ),
        figures=(
            StudyFigure(
                after_paragraph=1,
                number=1,
                title="Beam propagation through turbulence",
                asset="beam-distortion.svg",
                description="An orderly beam leaves a transmitter, passes through turbulent air that distorts its wavefront, and reaches the receiver as a spread, irregular spot.",
                caption="Atmospheric turbulence distorts a beam as it propagates toward the receiver.",
            ),
            _baseline_video(number=2, after_paragraph=3),
            StudyFigure(
                after_paragraph=7,
                number=3,
                title="From system model to dataset",
                asset="model-to-dataset.svg",
                description="Cameo components and layouts produce Hi-Fi Sim XML configuration files. Slurm schedules CPU and GPU simulations on the HPC cluster, producing matched runs, metrics, and provenance in the dataset.",
                caption="The workflow connects the component model and optical layout to simulation runs and their resulting data.",
            ),
        ),
    ),
    StudyPage(
        "background", "Background", ":material/waves:", "THE PHYSICS",
        "How adaptive optics works",
        (
            "Adaptive Optics (AO) combines optical hardware, measurements, and control algorithms to compensate for distortion. A wavefront describes how far different parts of a light wave have progressed. Atmospheric turbulence changes the speed of light slightly from place to place, disturbing that wavefront and changing the spot that reaches the receiver.",
        ),
        sections=(
            StudySection(
                title="The components",
                components=(
                    StudyComponent(
                        "Primary beam and Beacon Illumination Laser (BIL)",
                        "The primary laser produces the beam we want to deliver to the receiver. A Beacon Illumination Laser (BIL) provides reference light for sensing the distortion along the path. This light can return from a small illuminated area of the receiving target, or from a beacon at a selected distance.",
                    ),
                    StudyComponent(
                        "Deformable Mirror (DM)",
                        "A DM has a reflective surface whose shape can be changed by small actuators. These adjustments change the wavefront of the reflected beam, applying a correction before the primary beam leaves the system. Figure 1 shows how the actuators shape the mirror; Figure 2 shows a physical DM.",
                        figures=(
                            StudyFigure(
                                after_paragraph=1,
                                number=1,
                                title="How a deformable mirror changes shape",
                                asset="dm-actuators.svg",
                                description="A side view of a continuous reflective surface supported by actuators at different heights above a rigid base. Moving the actuators changes the mirror's shape.",
                                caption="Actuators change the shape of the reflective surface.",
                            ),
                            StudyFigure(
                                after_paragraph=1,
                                number=2,
                                title="Deformable mirror hardware",
                                asset="hardware/bmc-multi-dm.jpg",
                                description="A Boston Micromachines Multi-DM, showing its small square reflective surface at the center of a circular mount.",
                                caption="Multi-DM deformable mirror.",
                                presentation="photo",
                                source_label="Boston Micromachines",
                                source_url="https://bostonmicromachines.com/products/deformable-mirrors/standard-deformable-mirrors/",
                            ),
                        ),
                    ),
                    StudyComponent(
                        "Wavefront Sensor (WFS)",
                        "A WFS measures the returning beacon light. A Shack–Hartmann WFS uses an array of small lenses, called lenslets, to form a grid of spots on a camera. The movement of each spot indicates the local slope of the wavefront. Figure 3 illustrates this process; Figure 4 shows a physical WFS.",
                        figures=(
                            StudyFigure(
                                after_paragraph=1,
                                number=3,
                                title="How a Shack–Hartmann wavefront sensor works",
                                asset="wfs-lenslets.svg",
                                description="Small lenses focus separate patches of the incoming wavefront onto camera cells. The positions of the focused spots shift from their reference locations according to local wavefront slope.",
                                caption="Lenslets form spots on a camera; their shifts reveal wavefront slope.",
                            ),
                            StudyFigure(
                                after_paragraph=1,
                                number=4,
                                title="Shack–Hartmann wavefront sensor hardware",
                                asset="hardware/imagine-optic-haso-first.webp",
                                description="An Imagine Optic HASO FIRST Shack–Hartmann wavefront sensor, with a black instrument housing and circular optical entrance.",
                                caption="HASO FIRST wavefront sensor.",
                                presentation="photo",
                                source_label="Imagine Optic",
                                source_url="https://www.imagine-optic.com/products/haso4-first-wavefront-sensor/",
                            ),
                        ),
                    ),
                    StudyComponent(
                        "Reconstructor and controller",
                        "The reconstructor and controller are software elements running on a control computer. The reconstructor uses the WFS measurements to estimate the wavefront error. The controller translates that information into DM commands and repeatedly updates the correction as the atmosphere changes.",
                    ),
                    StudyComponent(
                        "Aperture, lenses, and beam splitters",
                        "The aperture is the opening through which light leaves and returns to the system. Lenses focus the beam and relay images of optical planes. Beam splitters direct light into different paths; a dichroic splitter separates or combines light by wavelength.",
                    ),
                ),
                sources=(
                    StudySource("ESO: wavefront sensing and control", "https://www.eso.org/sci/facilities/develop/ao/what_ao.html"),
                    StudySource("Gemini: AO hardware and dichroics", "https://www2.gemini.edu/instrumentation/gems/components"),
                ),
            ),
            StudySection(
                title="How the components work together",
                paragraphs=(
                    "Traditional Single-Conjugate AO (SCAO) uses one DM to apply the correction. In Figure 5, the BIL illuminates a small area of the receiving target. Some of this light returns through the atmosphere and is directed to the WFS. The reconstructor estimates the wavefront error, and the controller adjusts the DM. The primary beam reflects from that same DM and leaves through the aperture toward the receiver.",
                    "This is a closed control loop: measure the remaining distortion, update the mirror, and measure again. Its performance depends on how much detail the sensor can measure, how much the mirror can correct, and how quickly the loop can respond.",
                ),
                figures=(
                    StudyFigure(
                        after_paragraph=2,
                        number=5,
                        title="Single-conjugate adaptive optics",
                        asset="scao-concept.svg",
                        description="A BIL sends light to a receiving target. Reflected light returns through the shared aperture and deformable mirror to a wavefront sensor. The reconstructor and controller use the measurement to command the same mirror that conditions the outgoing primary beam.",
                        caption="A single-mirror AO feedback loop. Solid paths carry light; dashed control paths carry measurements and mirror commands. Conceptual layout, not to scale.",
                    ),
                ),
                sources=(StudySource("ESO: single-conjugate AO", "https://www.eso.org/sci/facilities/develop/ao/ao_modes.html"),),
            ),
            StudySection(
                title="Correction at different depths",
                paragraphs=(
                    "Turbulence is not evenly distributed between the transmitter and receiver. It can be stronger near warm ground, weaker elsewhere, and move at different speeds in different regions. Volumetric turbulence means these distortions are distributed through a three-dimensional volume of air, rather than concentrated at a single plane.",
                    "Multi-Conjugate AO (MCAO) uses multiple beacon measurements and DMs to address this distributed distortion. In the range-separated arrangement in Figure 6, a near beacon samples the nearer part of the path, while a far beacon samples the full path to the receiver. Relay lenses optically project the effect of each DM to a different plane, called its conjugate plane. The mirrors remain inside the transmitter, while their corrections act as though they were applied at different depths along the path.",
                    "Each WFS can contain information from more than one turbulent region. The control system uses these measurements to drive the mirrors, whose combined correction shapes the primary beam. This adds hardware and calibration effort, so the study examines when the improved correction is worth that complexity.",
                    "The near-field beacon is formed from light scattered back by the air. As a BIL pulse travels outward, a small fraction of its light returns toward the transmitter. The sensor accepts returning light during a short time window corresponding to the chosen distance—roughly halfway to the receiver in this example. This technique is called range gating. Most of the beam continues forward; the turn in the diagram represents the scattered light selected for measurement.",
                ),
                figures=(
                    StudyFigure(
                        after_paragraph=4,
                        number=6,
                        title="Multi-conjugate adaptive optics",
                        asset="mcao-concept.svg",
                        description="Near and far beacon returns sample different lengths of a path containing uneven turbulence. Two wavefront sensors feed the control system, which commands two deformable mirrors inside the transmitter. Relay optics conjugate the mirrors to different planes while the outgoing primary beam travels through both correction stages to the receiver.",
                        caption="Multiple sensing and correction stages address turbulence at different depths. This illustrates the range-separated beacon concept; astronomical MCAO commonly uses guide sources in different directions. Conceptual layout, not to scale.",
                    ),
                ),
                sources=(
                    StudySource("ESO: multi-conjugate AO", "https://www.eso.org/sci/facilities/develop/ao/ao_modes.html"),
                    StudySource("Gemini: mirrors at different conjugate planes", "https://www2.gemini.edu/instrumentation/gems/components"),
                ),
            ),
        ),
    ),
    StudyPage(
        "modeling-and-sim", "Modeling and sim", ":material/account_tree:", "THE TESTBED",
        "From reusable models to simulation data",
        (
            "Radiance has developed Glue, a frame-based simulation framework written in C++. It advances a simulation through time steps, updating its models at their configured rates. The framework is designed to support the computational performance needed for high-fidelity simulation.",
            "Glue uses inputs to parameterize a model and references to connect it to other models. For example, an input can set a lens's focal length, while a reference identifies the optical field entering that lens. These mechanisms allow the same components to be configured and composed into different systems.",
        ),
        sections=(
            StudySection(
                title="Modeling the framework in Cameo",
                paragraphs=(
                    "The framework itself was modeled in SysML v2 using Cameo. This provides a modular base library that can be imported into other projects. Figure 1 shows selected framework definitions and their inheritance relationships.",
                    "A Cameo plugin checks models that inherit from these definitions against the corresponding native Glue libraries. It then uses Glue's configuration tools to export a selected model instance as an XML configuration file. The relationship between the engineering model and executable configuration is retained as the component library grows.",
                ),
                figures=(
                    StudyFigure(
                        after_paragraph=2,
                        number=1,
                        title="Reusable Glue framework structure",
                        asset="modeling/framework-library.svg",
                        description="A Cameo view of Glue Core inheritance. TemporalObject and Executor inherit Object. OrderObject inherits TemporalObject. System inherits TemporalObject and ObjectContainer; Subsystem inherits OrderObject and ObjectContainer.",
                        caption="Glue Core inheritance in Cameo. Arrows point toward the base definitions.",
                        presentation="cameo",
                    ),
                ),
            ),
            StudySection(
                title="A reusable optics component library",
                paragraphs=(
                    "A domain-specific Cameo library was developed for optics on top of the Glue foundation. Its component definitions correspond one-to-one with the native C++ models: parameters represent registered inputs, and reference relationships represent the same connections used by the simulation. Figure 2 shows selected optical component definitions and their inheritance relationships.",
                    "This forms a reusable component library for future optics projects. Sources, propagation, turbulence, lenses, mirrors, sensors, and reconstruction algorithms can be selected and connected as needed. Shared capabilities, such as platforms and motion, come from the general-purpose Glue Models library.",
                ),
                figures=(
                    StudyFigure(
                        after_paragraph=2,
                        number=2,
                        title="Optics component library structure",
                        asset="modeling/optics-library.svg",
                        description="A Cameo view of selected optics inheritance. FieldSource, CameraModel, and WavefrontSensor inherit Glue Core OrderObject. LaserSource and BeamPropagation specialize FieldSource; GaussianLaserSource specializes LaserSource. ThinLens and DeformableMirror specialize BeamPropagation. PhysicalCamera specializes CameraModel, and ShackHartmannWfs specializes WavefrontSensor.",
                        caption="Selected optics component definitions in Cameo. Arrows point toward the base definitions.",
                        presentation="cameo",
                    ),
                ),
            ),
            StudySection(
                title="Composing the study layouts",
                paragraphs=(
                    "The study model uses the optics component library to define the arrangements being compared. It supplies component instances, their connections, parameter values, and calibration resources. The near and far beacons are modeled as light sources at their reference planes. Their returning fields share the same turbulence realizations and mirror surfaces as the primary beam.",
                    "Figure 3 shows the uncorrected layout. The primary beam passes through both turbulence regions before reaching the scoring model. The Turbulence block contains the near and far regions. This establishes the baseline against which correction is evaluated.",
                    "Space permits only the high-level subsystems to be shown here. When their components are combined, the high-fidelity simulation reveals in detail how turbulence affects a beam without correction, as shown in Figure 4. This illustrates the challenge that adaptive optics is designed to overcome.",
                    "Figure 5 shows SCAO. One far beacon, WFS, and control chain drive one DM to correct the full path. The primary beam is scored at the receiver, while the beacon branch also records sensing and correction performance.",
                    "Figure 6 illustrates what a static laboratory demonstration of the SCAO configuration in Figure 5 could look like. The primary beam and beacon travel in opposite directions along a shared optical axis. The focusing lens and exit aperture sit between the deformable mirror and the phase plates, which reproduce atmospheric distortion. A splitter sends the returning beacon to the WFS and a separate scoring camera, while the primary beam continues to its own scoring camera. An FPGA controller reads the WFS output and sends commands to the DM.",
                    "Figure 7 shows MCAO. Near and far beacon returns feed separate WFS and control chains, each associated with its DM. Both corrections act on the primary beam before it propagates through the atmosphere. The three layouts use the same component library and matched environmental conditions.",
                ),
                figures=(
                    StudyFigure(
                        after_paragraph=2,
                        number=3,
                        title="Uncorrected simulation layout",
                        asset="modeling/uncorrected-layout.svg",
                        description="A Cameo interconnection view connects Primary Source, Turbulence, and Primary Scoring. The Turbulence subsystem contains both the near and far turbulent regions.",
                        caption="Uncorrected layout in Cameo: a primary-beam baseline through the turbulent path.",
                        presentation="cameo",
                    ),
                    _baseline_video(number=4, after_paragraph=3),
                    StudyFigure(
                        after_paragraph=4,
                        number=5,
                        title="Single-conjugate simulation layout",
                        asset="modeling/scao-layout.svg",
                        description="A Cameo interconnection view of the SCAO layout shows the primary source, correction optics, turbulence, beacon source and return optics, wavefront sensing and control, and scoring relationships.",
                        caption="SCAO layout in Cameo: one beacon measurement and one mirror correction.",
                        presentation="cameo",
                    ),
                    StudyFigure(
                        after_paragraph=5,
                        number=6,
                        title="Static SCAO laboratory demonstration",
                        asset="modeling/scao-lab-bench.png",
                        description="A realistic illustration of an SCAO optical bench. Red primary light and cyan beacon light share one optical axis through the reflective DM, labeled focusing lens and exit aperture, and two phase plates. Upright beam splitters redirect light parallel to the table. The primary reaches its scoring camera. The returning beacon is divided between a separate scoring camera and a closed WFS. Cables connect the WFS to an FPGA controller and the controller to the DM.",
                        caption="A static laboratory demonstration of the SCAO configuration shown in Figure 5, using phase plates to reproduce atmospheric distortion.",
                    ),
                    StudyFigure(
                        after_paragraph=6,
                        number=7,
                        title="Multi-conjugate simulation layout",
                        asset="modeling/mcao-layout.svg",
                        description="A Cameo interconnection view of the MCAO layout shows primary and beacon beam paths through correction optics and turbulence, sensing and control feedback, and primary and beacon scoring.",
                        caption="MCAO layout in Cameo: two sensing and correction branches with a shared propagation environment.",
                        presentation="cameo",
                    ),
                ),
            ),
            StudySection(
                title="From Cameo to the HPC",
                paragraphs=(
                    "The campaign plugin connects Cameo to a High Performance Computing (HPC) cluster through SSH. It packages the configuration files, calibration resources, and sampling definition, then stages them on the cluster. Each sampled condition produces a concrete Glue configuration and a simulation run.",
                    "The campaign console lets the user start a campaign, inspect its progress, and retrieve completed data. Accepted jobs continue running when Cameo closes or the laptop disconnects. Each result retains the configuration, seeds, and resource versions needed to trace or repeat the run.",
                ),
            ),
            StudySection(
                title="Slurm and computing resources",
                paragraphs=(
                    "Slurm is the cluster's job scheduler. It queues work, assigns available CPU, memory, and GPU resources, starts jobs on the compute nodes, and tracks their status. The head node manages scheduling; the compute nodes perform the simulations. Completed outputs are moved from worker storage into shared result storage.",
                    "Figure 8 shows a recorded study allocation of 38 simultaneous simulations: four GPU runs and 34 CPU runs. The primary compute node runs two A30 GPU simulations and 24 CPU simulations. Four workstation nodes provide the remaining GPU and CPU capacity. The allocation preserves headroom for normal interactive use.",
                    "GPUs complete each simulation much faster. CPU runs still contribute useful throughput because we can run 34 of them at once.",
                ),
                figures=(
                    StudyFigure(
                        after_paragraph=2,
                        number=8,
                        title="Distributed study execution",
                        asset="modeling/hpc-execution.svg",
                        description="A laptop campaign plugin submits work through a Slurm head node. A primary compute node runs two A30 GPU and 24 CPU simulations. Four workstation nodes run three CPU; one M6000 GPU and two CPU; one M6000 GPU and two CPU; and three CPU simulations respectively. Results are transferred to shared storage. Recorded allocation from November 26, 2026.",
                        caption="Recorded allocation on November 26, 2026: 38 simultaneous simulations across five workers.",
                    ),
                ),
                tables=(
                    StudyTable(
                        title="Observed simulation runtimes",
                        columns=("Execution hardware", "Layout", "Observed range"),
                        rows=(
                            ("A30 GPU", "MCAO", "7–11 minutes"),
                            ("A30 GPU", "SCAO", "6–10 minutes"),
                            ("M6000 GPU", "SCAO", "45–65 minutes"),
                            ("CPU", "MCAO/SCAO", "24–33 hours"),
                            ("CPU", "Uncorrected", "10–40 hours"),
                        ),
                    ),
                ),
            ),
        ),
    ),
    PARAMETER_SPACE,
    DATASETS,
    OBSERVATIONS,
    StudyPage(
        "forward-work", "Forward work", ":material/explore:", "WHAT COMES NEXT",
        "Extending the study and the engineering capability",
        (),
        sections=(
            StudySection(
                title="A broader study with the corrected configuration",
                paragraphs=(
                    "The next step for this study is to correct the focus, aperture clipping, and scoring issues described in Observations, then repeat the comparison across a larger parameter space. This work is underway. The expanded study will examine where MCAO provides a meaningful advantage, where it offers little benefit, and which performance tradeoffs accompany the correction.",
                    "The follow-on configuration also includes a finite response time for the deformable mirrors, along with command delay and correction limits. Qualification of this configuration is underway. These upgrades will be evaluated in the new scientific runs; the dataset and EDA delivered for the class remain unchanged.",
                ),
            ),
            StudySection(
                title="A funded laboratory demonstration",
                paragraphs=(
                    "Once strong, repeatable observations have been established in simulation, the study will be ready to progress to a laboratory bench demonstration. A physical setup would allow the modeled behavior to be compared with measured performance. This next step would require funded work.",
                ),
            ),
            StudySection(
                title="Integration across optical engineering tools",
                paragraphs=(
                    "The component library should support a more connected workflow with Zemax, an optical design and simulation tool. Extending the existing import capability would allow optical designs, system models, and simulation configurations to remain aligned as work moves between applications.",
                ),
            ),
            StudySection(
                title="Motion and beam steering",
                paragraphs=(
                    "The current study uses a static optical arrangement. Future applications will require the component library to represent moving platforms and beam direction through gimbals, beam director assemblies, and fast-steering mirrors. These capabilities should integrate with the existing propagation, sensing, and correction models.",
                ),
            ),
            StudySection(
                title="Broader verification and validation",
                paragraphs=(
                    "Both the study and the component library require further model validation. Initial component comparisons have used respected scientific libraries, including HCIPy for wave optics and FiPy for thermal evolution. Further comparisons should use established government-owned simulation tools with extensive verification and validation histories, followed by physical measurements where available.",
                ),
            ),
            StudySection(
                title="More general HPC orchestration",
                paragraphs=(
                    "The original campaign plugin was developed around the HPC resources available at Radiance. A next step is to make its resource definitions, scheduling policies, and deployment settings more general so the same workflow can support other clusters without project-specific implementation changes.",
                ),
            ),
        ),
    ),
)
