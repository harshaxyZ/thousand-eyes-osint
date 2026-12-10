"""Domain workers: each one owns a question about the person, not a website."""

from .base import WorkerContext, run_specs, specs_for
from .mapping import ingest

__all__ = ["WorkerContext", "run_specs", "specs_for", "ingest"]
