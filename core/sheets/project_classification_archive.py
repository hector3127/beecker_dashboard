"""Frozen compatibility data; the retired Google tab is never refreshed."""

ARCHIVE_NAME = "__project_classification_archive__"
RETIRED_NAMES = ("CatalagoProyectos", "CatalogoProyectos")


def retired_catalog(name: str) -> bool:
    """Recognize original spellings without treating the archive as remote."""
    return name.strip().casefold() in {n.casefold() for n in RETIRED_NAMES}
