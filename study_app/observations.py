"""Study limitations followed by the delivered analysis notebook."""
from .models import StudyFigure, StudyNotebook, StudyPage


OBSERVATIONS=StudyPage(
    'observations','Observations',':material/monitoring:','THE ANALYSIS',
    'What the data shows',
    (
        'A configuration error was discovered after the dataset was generated. The primary beam was not focused as intended, and the broad scoring area made performance differences harder to distinguish. Further review also identified unintended clipping at optical apertures. Figure 1 illustrates the effect of correcting the focus.',
        'The EDA remains a valid description of the data that was produced, but these configuration issues limit the technical conclusions that can be drawn. The dataset should be regenerated with the corrected configuration, then evaluated using the same repeatable analysis. For this assignment, the notebook reports only observations supported by the existing data.',
    ),
    figures=(
        StudyFigure(2,1,'The effect of correcting the focus',
            'observations/focus-comparison.mp4',
            'Original focus in the top row and corrected focus in the bottom row; columns show undistorted, SCAO and MCAO receiver spots.',
            'Original focus above; corrected focus below. Columns show the undistorted reference, SCAO and MCAO.',presentation='video'),
    ),
    notebooks=(
        StudyNotebook('Exploratory data analysis', 'notebooks/observations.ipynb',
            'static/notebooks/observations.html'),
    ),
)
