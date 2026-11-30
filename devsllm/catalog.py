"""Model catalogue.

One place to inspect class-declared model IDs. A provider may update its list
in the background after it is initialized; listing does not initialize providers
or verify that any upstream endpoint is live.
"""

from __future__ import annotations

import difflib
import threading
from typing import Dict, Iterable, List, Optional

from .providers.base import OpenAICompatibleProvider


def _provider_classes() -> Dict[str, type]:
    """Every concrete text provider, name -> class."""
    from . import providers as package

    found: Dict[str, type] = {}
    for name in dir(package):
        obj = getattr(package, name)
        if (
            isinstance(obj, type)
            and issubclass(obj, OpenAICompatibleProvider)
            and obj is not OpenAICompatibleProvider
            and not name.startswith("_")
        ):
            found[name] = obj
    return found


class Catalog:
    """Provider/model inventory with fuzzy lookup."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._models: Dict[str, List[str]] = {}

    # -- inventory ---------------------------------------------------------
    def refresh(self) -> Dict[str, List[str]]:
        with self._lock:
            models: Dict[str, List[str]] = {}
            for name, cls in _provider_classes().items():
                declared = getattr(cls, "AVAILABLE_MODELS", None)
                if isinstance(declared, (list, tuple)) and declared:
                    models[name] = [str(m) for m in declared]
                else:
                    # Avoid adapter construction or network discovery here.
                    models[name] = []
            self._models = models
            return {name: list(entries) for name, entries in models.items()}

    def list(self, refresh: bool = False) -> Dict[str, List[str]]:
        if refresh or not self._models:
            return self.refresh()
        return {name: list(entries) for name, entries in self._models.items()}

    def get(self, provider: str) -> List[str]:
        models = self.list()
        for name, entries in models.items():
            if name.lower() == provider.lower():
                return entries
        return []

    def providers(self) -> List[str]:
        return sorted(self.list())

    def total(self) -> int:
        return sum(len(v) for v in self.list().values())

    # Backward-friendly names also used in the documentation.
    def count(self) -> int:
        return self.total()

    def search(self, needle: str, limit: int = 10) -> List[str]:
        return self.find(needle, limit=limit)

    # -- lookup ------------------------------------------------------------
    def qualified(self) -> List[str]:
        """Every model as ``Provider/model`` — the canonical addressing form."""
        return [f"{provider}/{m}" for provider, models in self.list().items() for m in models]

    def find(self, needle: str, limit: int = 10) -> List[str]:
        """Fuzzy search over qualified ids."""
        haystack = self.qualified()
        lowered = needle.lower()
        hits = [q for q in haystack if lowered in q.lower()]
        if hits:
            return hits[:limit]
        return difflib.get_close_matches(needle, haystack, n=limit, cutoff=0.5)


model = Catalog()
"""Default catalogue instance: ``devsllm.model.list()['Gemini']``."""

llm = model
"""Backwards-friendly alias."""


def providers_with_models(classes: Optional[Iterable[type]] = None) -> List[str]:
    if classes is None:
        return model.providers()
    return sorted(
        cls.__name__ for cls in classes if getattr(cls, "AVAILABLE_MODELS", None)
    )
