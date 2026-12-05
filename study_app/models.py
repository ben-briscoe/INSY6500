"""Typed content shared by the study pages and renderer."""
from dataclasses import dataclass


@dataclass(frozen=True)
class StudyFigure:
    after_paragraph: int
    number: int
    title: str
    asset: str
    description: str
    caption: str
    presentation: str = "diagram"
    source_label: str = ""
    source_url: str = ""
    wide: bool = False


@dataclass(frozen=True)
class StudySource:
    label: str
    url: str


@dataclass(frozen=True)
class StudyComponent:
    name: str
    description: str
    figures: tuple[StudyFigure, ...] = ()


@dataclass(frozen=True)
class StudyTable:
    title: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    note: str = ""


@dataclass(frozen=True)
class StudySection:
    title: str
    paragraphs: tuple[str, ...] = ()
    figures: tuple[StudyFigure, ...] = ()
    components: tuple[StudyComponent, ...] = ()
    sources: tuple[StudySource, ...] = ()
    tables: tuple[StudyTable, ...] = ()


@dataclass(frozen=True)
class StudyNotebook:
    title: str
    source: str
    document: str


@dataclass(frozen=True)
class StudyPage:
    slug: str
    label: str
    icon: str
    eyebrow: str
    title: str
    paragraphs: tuple[str, ...]
    figures: tuple[StudyFigure, ...] = ()
    sections: tuple[StudySection, ...] = ()
    notebooks: tuple[StudyNotebook, ...] = ()

