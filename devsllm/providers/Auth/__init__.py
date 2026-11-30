"""Authentication-required OpenAI-compatible providers."""

from devsllm.providers.Auth.cerebras import Cerebras
from devsllm.providers.Auth.deep_ai import DeepAI
from devsllm.providers.Auth.groq import Groq
from devsllm.providers.Auth.huggingface import HuggingFace
from devsllm.providers.Auth.nvidia import Nvidia
from devsllm.providers.Auth.openrouter import OpenRouter
from devsllm.providers.Auth.sambanova import Sambanova
from devsllm.providers.Auth.textpollinations import TextPollinations
from devsllm.providers.Auth.together_ai import TogetherAI
from devsllm.providers.Auth.two_ai import TwoAI
from devsllm.providers.Auth.upstage import Upstage
from devsllm.providers.Auth.zenmux import Zenmux
from devsllm.providers.Auth.uncensoredchat import UncensoredChat

__all__ = [
    "DeepAI",
    "TogetherAI",
    "TwoAI",
    "Cerebras",
    "Groq",
    "HuggingFace",
    "Nvidia",
    "OpenRouter",
    "Sambanova",
    "TextPollinations",
    "Upstage",
    "Zenmux",
    "UncensoredChat"
]
