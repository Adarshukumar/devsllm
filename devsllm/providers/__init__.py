# This file marks the directory as a Python package.
# Static imports for all llm provider modules
#
# 2026-06-12: Ayle, Elmo, SonusAI, Meta were moved to
# devsllm/Provider/UNFINISHED/ (their upstreams went away).

# Base classes and utilities
from devsllm.providers.base import (
    BaseChat,
    BaseCompletions,
    FunctionDefinition,
    FunctionParameters,
    OpenAICompatibleProvider,
    SimpleModelList,
    Tool,
    ToolDefinition,
)

from devsllm.providers.utils import (
    ChatCompletion,
    ChatCompletionChunk,
    ChatCompletionMessage,
    Choice,
    ChoiceDelta,
    CompletionUsage,
    FunctionCall,
    ModelData,
    ModelList,
    ToolCall,
    ToolCallType,
    ToolFunction,
    count_tokens,
    format_prompt,
    get_last_user_message,
    get_system_prompt,
)
# Provider implementations
from devsllm.providers.Auth import (
    Cerebras,
    DeepAI,
    Groq,
    HuggingFace,
    Nvidia,
    OpenRouter,
    Sambanova,
    TogetherAI,
    TwoAI,
    Upstage,
    Zenmux,
    UncensoredChat,
    TextPollinations
)
from devsllm.providers.ai4chat import AI4Chat
from devsllm.providers.aiforg import AIForg
from devsllm.providers.askmeai import AskMeAI
from devsllm.providers.chatjimmy import ChatJimmy
from devsllm.providers.akashgpt import AkashGPT
from devsllm.providers.chatgpt import ChatGPT, ChatGPTReversed
from devsllm.providers.chatbotchatapp import ChatBotChatApp
from devsllm.providers.deepinfra import DeepInfra
from devsllm.providers.allenai import AllenAI
from devsllm.providers.gemini import Gemini
from devsllm.providers.gptfree import GptFree
from devsllm.providers.ibm import IBM
from devsllm.providers.k2think import K2Think
from devsllm.providers.liquid import Liquid
from devsllm.providers.miklium import Miklium
from devsllm.providers.netwrck import Netwrck
from devsllm.providers.notegpt import NoteGPT
from devsllm.providers.rewind import RewindAI
from devsllm.providers.ollama_swarm import OllamaSwarm
from devsllm.providers.pi import PiAI
from devsllm.providers.toolbaz import Toolbaz
from devsllm.providers.typliai import TypliAI
from devsllm.providers.venice import Venice
from devsllm.providers.wisecat import WiseCat
from devsllm.providers.zai import Zai

# List of all exported names
__all__ = [
    # Base classes and utilities
    "OpenAICompatibleProvider",
    "SimpleModelList",
    "BaseChat",
    "BaseCompletions",
    "Tool",
    "ToolDefinition",
    "FunctionParameters",
    "FunctionDefinition",
    # Utils
    "ChatCompletion",
    "ChatCompletionChunk",
    "Choice",
    "ChoiceDelta",
    "ChatCompletionMessage",
    "CompletionUsage",
    "ToolCall",
    "ToolFunction",
    "FunctionCall",
    "ToolCallType",
    "ModelData",
    "ModelList",
    "format_prompt",
    "get_system_prompt",
    "get_last_user_message",
    "count_tokens",
    # Providers
    "DeepAI",
    "PiAI",
    "TogetherAI",
    "TwoAI",
    "AI4Chat",
    "AkashGPT",
    "AllenAI",
    "AskMeAI",
    "Cerebras",
    "ChatGPT",
    "ChatGPTReversed",
    "ChatBotChatApp",
    "DeepInfra",
    "AIForg",
    "Gemini",
    "GptFree",
    "IBM",
    "ChatJimmy",
    "K2Think",
    "Liquid",
    "Netwrck",
    "RewindAI",
    "Nvidia",
    "OllamaSwarm",
    "OpenRouter",
    "TextPollinations",
    "Toolbaz",
    "Upstage",
    "WiseCat",
    "Zenmux",
    "Sambanova",
    "TypliAI",
    "UncensoredChat",
    "Venice",
    "Zai",
    "Miklium",
    "NoteGPT",

]
