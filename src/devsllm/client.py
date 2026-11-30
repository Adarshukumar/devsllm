"""DevsLLM client — the whole public surface.

    from devsllm import Client

    client = Client()
    r = client.chat.completions.create(model="auto", messages=[{"role": "user", "content": "hi"}])
    print(r.choices[0].message.content)

Design notes
------------
* **Text only.** One method family (`chat.completions`) plus the catalogue.
* **Addressing.** `"auto"` picks a provider, `"Provider/model"` pins one,
  a bare model id is matched (exact -> substring -> fuzzy), and `provider=`
  overrides everything.
* **Failover.** If a provider raises or returns an empty completion, the next
  candidate is tried (bounded by ``attempts``) and the trail is reported.
* **Streaming is honest.** The first chunk is pulled before the generator is
  handed back, so a provider that dies instantly fails over instead of
  producing a silent empty stream.
"""

from __future__ import annotations

import difflib
import random
import threading
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from typing import (
    Any,
    Dict,
    Generator,
    Iterable,
    Iterator,
    List,
    Optional,
    Sequence,
    Tuple,
    Type,
)

from .catalog import model as catalog
from .providers.base import OpenAICompatibleProvider
from .providers.utils import ChatCompletion, ChatCompletionChunk

__all__ = ["Client", "ProviderError", "NoProviderAvailable"]


class ProviderError(RuntimeError):
    """A single provider attempt failed."""


class NoProviderAvailable(RuntimeError):
    """Every candidate failed; ``trail`` explains what happened."""

    def __init__(self, message: str, trail: Optional[List[str]] = None) -> None:
        super().__init__(message)
        self.trail = trail or []


def _providers() -> Dict[str, Type[OpenAICompatibleProvider]]:
    from . import providers as package

    found: Dict[str, Type[OpenAICompatibleProvider]] = {}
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


_MODEL_CACHE: Dict[str, List[str]] = {}


def _models_of(cls: Type[OpenAICompatibleProvider]) -> List[str]:
    """Declared models for a provider class.

    ``AVAILABLE_MODELS`` is a plain list on most providers but a ``property``
    on a few, so anything that is not a list is resolved by instantiating the
    provider once (and cached — instantiation can open a session).
    """
    name = cls.__name__
    if name in _MODEL_CACHE:
        return _MODEL_CACHE[name]

    declared = cls.__dict__.get("AVAILABLE_MODELS") or getattr(cls, "AVAILABLE_MODELS", None)
    models: List[str] = []
    if isinstance(declared, (list, tuple)):
        models = [str(m) for m in declared]
    else:
        try:
            models = [str(m) for m in cls().models.list()]
        except Exception:
            models = []
    _MODEL_CACHE[name] = models
    return models


def _text(message: Any) -> str:
    content = getattr(message, "content", None)
    if content is None and isinstance(message, dict):
        content = message.get("content")
    return content if isinstance(content, str) else ""


def _usable(response: Any) -> bool:
    choices = getattr(response, "choices", None) or []
    if not choices:
        return False
    message = getattr(choices[0], "message", None)
    if message is None:
        return False
    if getattr(message, "tool_calls", None):
        return True
    return bool(_text(message).strip())


class Completions:
    """``client.chat.completions`` — OpenAI-shaped."""

    def __init__(self, client: "Client") -> None:
        self._client = client

    # -- public ------------------------------------------------------------
    def create(
        self,
        *,
        model: str = "auto",
        messages: Sequence[Dict[str, Any]],
        stream: bool = False,
        provider: Optional[str] = None,
        exclude: Optional[Iterable[str]] = None,
        attempts: Optional[int] = None,
        **kwargs: Any,
    ) -> Any:
        chain = self._client._plan(model, provider=provider, exclude=exclude)
        if not chain:
            raise NoProviderAvailable(f"no provider matched model={model!r}")
        budget = attempts or self._client.attempts
        trail: List[str] = []

        for attempt, (name, cls, resolved) in enumerate(chain[:budget], start=1):
            try:
                if stream:
                    def open_stream(name=name, cls=cls, resolved=resolved):
                        instance = self._client._instance(name, cls)
                        generator = instance.chat.completions.create(
                            model=resolved, messages=list(messages), stream=True, **kwargs
                        )
                        iterator = iter(generator)
                        # Some providers open with a role-only chunk; skip those and
                        # require real content before handing back a generator, so a
                        # dead stream fails over instead of yielding nothing.
                        return self._first_content(name, iterator), iterator

                    first, iterator = self._client._guarded(name, open_stream)
                    self._client._note(name, ok=True)
                    self._client._print(f"[devsllm] {name}/{resolved} (attempt {attempt}, streaming)")
                    return self._relay(first, iterator)
                response = self._client._guarded(
                    name,
                    lambda name=name, cls=cls, resolved=resolved: self._client._instance(
                        name, cls
                    )
                    .chat.completions.create(model=resolved, messages=list(messages), **kwargs),
                )
                if not _usable(response):
                    raise ProviderError(f"{name}: empty completion")
                self._client._note(name, ok=True)
                self._client._print(f"[devsllm] {name}/{resolved} (attempt {attempt})")
                return response
            except StopIteration:
                self._client._note(name, ok=False)
                trail.append(f"{name}: empty stream")
            except Exception as exc:  # noqa: BLE001 - any provider failure is a failover signal
                self._client._note(name, ok=False)
                trail.append(f"{name}: {type(exc).__name__}: {exc}".replace("\n", " ")[:200])
        raise NoProviderAvailable(
            "; ".join(trail) if trail else f"no usable provider for {model!r}", trail
        )

    @staticmethod
    def _first_content(name: str, iterator: Iterator[Any], lookahead: int = 8) -> Any:
        for _ in range(lookahead):
            try:
                chunk = next(iterator)
            except StopIteration as exc:
                raise ProviderError(f"{name}: stream ended before any content") from exc
            delta = getattr(getattr(chunk, "choices", [None])[0], "delta", None)
            if getattr(delta, "content", None):
                return chunk
        raise ProviderError(f"{name}: first {lookahead} stream chunks carried no content")

    @staticmethod
    def _relay(first: ChatCompletionChunk, rest: Iterable[Any]) -> Generator[Any, None, None]:
        yield first
        for chunk in rest:
            yield chunk


class Chat:
    def __init__(self, client: "Client") -> None:
        self.completions = Completions(client)


class Client:
    """Entry point. Caches provider instances; picks and fails over for you."""

    def __init__(
        self,
        *,
        provider: Optional[Type[OpenAICompatibleProvider]] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        proxies: Optional[dict] = None,
        exclude: Optional[Iterable[str]] = None,
        drop_auth_providers: bool = True,
        attempts: int = 5,
        timeout: Optional[float] = 25.0,
        print_provider_info: bool = False,
    ) -> None:
        self.provider = provider
        self.default_model = model or "auto"
        self.api_key = api_key
        self.proxies = proxies
        self.exclude = {e.lower() for e in (exclude or ())}
        self.drop_auth_providers = drop_auth_providers
        self.attempts = max(1, int(attempts))
        self.timeout = timeout
        self.print_provider_info = print_provider_info

        self._lock = threading.RLock()
        self._instances: Dict[str, OpenAICompatibleProvider] = {}
        self._failures: Dict[str, int] = {}
        self._registry = _providers()

        self.chat = Chat(self)

    # -- introspection -----------------------------------------------------
    @property
    def registry(self) -> Dict[str, Type[OpenAICompatibleProvider]]:
        return dict(self._registry)

    def available(self) -> List[str]:
        """Provider names this client may route to."""
        names = []
        for name, cls in sorted(self._registry.items()):
            if name.lower() in self.exclude:
                continue
            if self.drop_auth_providers and getattr(cls, "required_auth", False):
                continue
            names.append(name)
        return names

    def models(self, refresh: bool = False) -> Dict[str, List[str]]:
        return catalog.list(refresh=refresh)

    def inventory(self) -> List[Dict[str, Any]]:
        """Provider names with readiness flags — what the CLI and server report."""
        ready = set(self.available())
        return [
            {
                "provider": name,
                "routable": name in ready,
                "requires_key": bool(getattr(cls, "required_auth", False)),
                "models": len(_models_of(cls)),
            }
            for name, cls in sorted(self._registry.items())
        ]

    @staticmethod
    def get_chat_providers() -> List[str]:
        return sorted(_providers())

    # -- internals ---------------------------------------------------------
    def _instance(self, name: str, cls: Type[OpenAICompatibleProvider]) -> OpenAICompatibleProvider:
        with self._lock:
            instance = self._instances.get(name)
            if instance is None:
                instance = cls(api_key=self.api_key) if self.api_key else cls()
                self._instances[name] = instance
            return instance

    def _guarded(self, name: str, fn: Any, timeout: Optional[float] = None) -> Any:
        """Run one provider attempt with a hard deadline.

        Provider code is third-party and some of it blocks (browser sessions,
        hung sockets). A thread is abandoned rather than killed — daemon, so the
        process still exits — but the caller fails over immediately.
        """
        limit = timeout or self.timeout
        if not limit or limit <= 0:
            return fn()
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            return pool.submit(fn).result(timeout=limit)
        except FutureTimeout as exc:
            raise ProviderError(f"{name}: timed out after {limit}s") from exc
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def _note(self, name: str, *, ok: bool) -> None:
        """Cheap in-process scoreboard: providers that just failed go last."""
        with self._lock:
            if ok:
                self._failures.pop(name, None)
            else:
                self._failures[name] = self._failures.get(name, 0) + 1

    def _rank(self, pool: List["Tuple[str, Type[OpenAICompatibleProvider]]"]):
        """Shuffle for variety, then stable-sort known-bad providers to the back."""
        pool = list(pool)
        random.shuffle(pool)
        return sorted(pool, key=lambda item: self._failures.get(item[0], 0))

    def _print(self, text: str) -> None:
        if self.print_provider_info:
            print(text)

    def _plan(
        self,
        model: str,
        *,
        provider: Optional[str] = None,
        exclude: Optional[Iterable[str]] = None,
    ) -> List[Tuple[str, Type[OpenAICompatibleProvider], str]]:
        """Return [(provider_name, class, model)] in preference order."""
        skip = {e.lower() for e in (exclude or ())} | self.exclude

        def allowed(name: str, cls: Type[OpenAICompatibleProvider]) -> bool:
            if name.lower() in skip:
                return False
            if self.drop_auth_providers and getattr(cls, "required_auth", False):
                return False
            return True

        pinned = provider or getattr(self.provider, "__name__", None)
        if pinned:
            for name, cls in self._registry.items():
                if name.lower() == pinned.lower():
                    bare = model
                    if "/" in model and model.split("/", 1)[0].lower() == name.lower():
                        bare = model.split("/", 1)[1]
                    return [(name, cls, bare)]

        if "/" in model:
            head, tail = model.split("/", 1)
            for name, cls in self._registry.items():
                if name.lower() == head.lower() and allowed(name, cls):
                    return [(name, cls, tail)]

        pool = [(n, c) for n, c in self._registry.items() if allowed(n, c)]

        if model in ("auto", ""):
            return [(n, c, (_models_of(c) or ["auto"])[0]) for n, c in self._rank(pool)]

        exact = [(n, c) for n, c in pool if model in _models_of(c)]
        if exact:
            return [(n, c, model) for n, c in self._rank(exact)] + [
                (n, c, model) for n, c in self._rank(pool) if (n, c) not in exact
            ]

        lowered = model.lower()
        partial = [(n, c) for n, c in pool if any(lowered in m.lower() for m in _models_of(c))]
        if partial:
            return [(n, c, model) for n, c in self._rank(partial)] + [
                (n, c, model) for n, c in self._rank(pool) if (n, c) not in partial
            ]

        flat = {m: (n, c) for n, c in pool for m in _models_of(c)}
        close = difflib.get_close_matches(model, list(flat), n=3, cutoff=0.6)
        fuzzy = [(*flat[m], m) for m in close]
        return fuzzy or [(n, c, model) for n, c in pool[:2]]

    # -- convenience -------------------------------------------------------
    def ask(self, prompt: str, model: Optional[str] = None, **kwargs: Any) -> str:
        """One-shot helper: prompt in, text out."""
        response = self.chat.completions.create(
            model=model or self.default_model,
            messages=[{"role": "user", "content": prompt}],
            **kwargs,
        )
        return _text(response.choices[0].message)

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<DevsLLM Client providers={len(self._registry)} attempts={self.attempts}>"
