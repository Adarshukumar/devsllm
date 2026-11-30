"""DevsLLM — text providers, one interface.

    from devsllm import Client
    Client().chat.completions.create(model="auto", messages=[...])

Text only, by design: no image models, no speech, no AI-search wrappers.
"""

import os as _os

from .version import __prog__, __version__

# Provider code carries ``ic(...)`` debug calls. Libraries should be quiet:
# enable them only when the caller asks for it.
try:  # pragma: no cover - cosmetic
    from litprinter import ic as _ic

    if not _os.environ.get("DEVSLLM_DEBUG"):
        _ic.disable()
except Exception:  # pragma: no cover
    pass

# Order matters: identity and the base types must exist before provider modules
# import them from the package root.
from .identity import AgentSmith, agent
from .core import AIProviderError, ModelList, SimpleModelList, Tool
from .errors import *  # noqa: F401,F403
from .toolkit import *  # noqa: F401,F403

from .providers import *  # noqa: F401,F403

from .catalog import Catalog, model
from .client import Client, NoProviderAvailable, ProviderError

__all__ = [
    "Client",
    "ProviderError",
    "NoProviderAvailable",
    "Catalog",
    "model",
    "Tool",
    "ModelList",
    "SimpleModelList",
    "AIProviderError",
    "AgentSmith",
    "agent",
    "__version__",
]
