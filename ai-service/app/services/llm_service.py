"""LLM service — any OpenAI-compatible API: OpenAI, an EU provider such as
Mistral (OPENAI_BASE_URL), or a local Ollama, which speaks the same protocol.

Provides a unified asynchronous interface — ``agenerate(prompt)`` for a
whole answer, ``astream(prompt)`` for one streamed piece by piece —
regardless of the provider. Built on the official ``openai`` SDK alone: the
LangChain wrappers it replaces brought a large dependency tree, and its
vulnerabilities, for three function calls.
"""

import time
from typing import AsyncIterator, Dict, List, Optional, Union

import httpx
from loguru import logger
from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI

from app.core.config import settings
from app.services.output_guard import StreamGuard, strip_instruction_echo, truncate_loop

DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"

# A bare prompt (sent as one user message) or a full list of chat messages.
Prompt = Union[str, List[Dict[str, str]]]


def clean_answer(text: str) -> str:
    """A whole answer without a leading instruction echo, cut where it loops."""
    return truncate_loop(strip_instruction_echo(text))


class LLMUnavailableError(Exception):
    """No answer could be generated: no backend, or the backend failed.

    Raised instead of returning an error text: a string would be shown, stored
    and translated as if it were the answer. Mapped to HTTP 503 in main.py.
    """

    def __init__(self, user_message: str, reason: str = "") -> None:
        super().__init__(reason or user_message)
        self.user_message = user_message


def _describe(exc: BaseException) -> str:
    """Log line for a provider error: its type and status, never its body
    (which can echo the prompt, hence user data)."""
    status = getattr(exc, "status_code", None)
    return f"{type(exc).__name__}" + (f" (HTTP {status})" if status else "")


UNAVAILABLE_MESSAGE = (
    "⚠️  Le service IA n'est pas encore disponible. "
    "Veuillez réessayer dans quelques instants. "
    "Si le problème persiste, consultez service-public.fr."
)
GENERATION_ERROR_MESSAGE = (
    "⚠️  Une erreur est survenue lors de la génération de la réponse. "
    "Veuillez réessayer ou consulter service-public.fr."
)


class LLMService:
    """One OpenAI-compatible chat model, chosen at startup."""

    def __init__(self) -> None:
        self._client: Optional[AsyncOpenAI] = None
        self._model = ""
        self._temperature = settings.openai_temperature
        self._max_tokens = settings.openai_max_tokens
        self._http_base = ""
        self._http_key = ""

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def initialise(self) -> None:
        """Probe available LLM backends and set up the active one."""
        if settings.use_openai and settings.openai_api_key:
            self._setup_openai()
        else:
            self._setup_ollama()

    def _setup_ollama(self) -> None:
        """Use the local Ollama instance if it answers, OpenAI otherwise."""
        base_url = settings.ollama_base_url.rstrip("/")
        try:
            httpx.get(f"{base_url}/api/tags", timeout=5).raise_for_status()
        except httpx.HTTPError as exc:
            logger.warning(f"Ollama not available ({type(exc).__name__}). Trying OpenAI fallback…")
            self._setup_openai()
            return

        # Ollama serves the OpenAI protocol under /v1; it ignores the key.
        self._http_base = f"{base_url}/v1"
        self._http_key = "ollama"
        self._client = AsyncOpenAI(
            base_url=self._http_base,
            api_key=self._http_key,
            timeout=settings.openai_timeout_seconds,
        )
        self._model = settings.ollama_model
        logger.info(f"Ollama backend ready — model: {self._model} @ {base_url}")

    def _setup_openai(self) -> None:
        """Set up OpenAI or a compatible provider (model from ``OPENAI_MODEL``)."""
        if not settings.openai_api_key:
            logger.warning(
                "Neither Ollama nor OpenAI is available. "
                "The service will run in degraded mode."
            )
            return

        base_url = settings.openai_base_url or DEFAULT_OPENAI_BASE_URL
        self._http_base = base_url.rstrip("/")
        self._http_key = settings.openai_api_key
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            # Always explicit: the SDK also reads OPENAI_BASE_URL from the
            # environment, and docker-compose passes it as an empty string
            # when unset — which the SDK takes for a URL and fails every
            # request with "Connection error".
            base_url=base_url,
            timeout=settings.openai_timeout_seconds,
        )
        self._model = settings.openai_model
        logger.info(f"OpenAI-compatible backend ready — model: {self._model} @ {base_url}")

    async def _agenerate_httpx(self, prompt: Prompt, max_tokens: Optional[int] = None) -> str:
        """Fallback when the OpenAI SDK fails (e.g. AppLocker blocking jiter)."""
        headers = {"Authorization": f"Bearer {self._http_key}"}
        payload = self._request(prompt, False, max_tokens)
        async with httpx.AsyncClient(timeout=settings.openai_timeout_seconds) as client:
            r = await client.post(
                f"{self._http_base}/chat/completions",
                headers=headers,
                json=payload,
            )
            r.raise_for_status()
            data = r.json()
            choices = data.get("choices") or []
            if not choices:
                return ""
            msg = choices[0].get("message") or {}
            return msg.get("content") or ""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    #
    # Asynchronous on purpose: the service runs on a single event loop, and a
    # blocking LLM call (up to OPENAI_TIMEOUT_SECONDS) froze every other
    # request meanwhile, health checks included.

    def _request(self, prompt: Prompt, stream: bool, max_tokens: Optional[int] = None) -> dict:
        messages = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt
        return {
            "model": self._model,
            "messages": messages,
            "temperature": self._temperature,
            "max_tokens": max_tokens or self._max_tokens,
            "stream": stream,
        }

    async def agenerate(
        self, prompt: Prompt, *, max_tokens: Optional[int] = None, guard: bool = True
    ) -> str:
        """Generate a text response for *prompt*.

        *max_tokens* overrides ``OPENAI_MAX_TOKENS`` (a translation needs room
        for the whole text). *guard* applies :func:`clean_answer`; off for a
        translation, whose source may itself repeat.

        Raises :class:`LLMUnavailableError` when no backend is configured or
        the backend fails.
        """
        if self._client is None:
            raise LLMUnavailableError(UNAVAILABLE_MESSAGE, "no LLM backend")

        try:
            completion = await self._client.chat.completions.create(**self._request(prompt, False, max_tokens))
            answer = completion.choices[0].message.content or ""
            return clean_answer(answer) if guard else answer
        except (APITimeoutError, APIStatusError) as exc:
            # A timeout, or an answer from the provider (401, 429, 400…):
            # asking again over HTTP would double the wait and the bill.
            logger.error(f"LLM generation error: {_describe(exc)}")
            raise LLMUnavailableError(GENERATION_ERROR_MESSAGE, _describe(exc)) from None
        except APIConnectionError as exc:
            # Windows AppLocker sometimes blocks the OpenAI SDK's transport;
            # retry once over plain HTTP so local llama.cpp keeps working.
            logger.warning(f"LLM SDK connection error ({_describe(exc)}); retrying via httpx…")
            try:
                answer = await self._agenerate_httpx(prompt, max_tokens)
                return clean_answer(answer) if guard else answer
            except Exception as exc2:  # noqa: BLE001
                logger.error(f"LLM generation error: {_describe(exc2)}")
                raise LLMUnavailableError(GENERATION_ERROR_MESSAGE, _describe(exc2)) from None
        except Exception as exc:  # noqa: BLE001 — anything else: no answer, no retry
            logger.error(f"LLM generation error: {_describe(exc)}")
            raise LLMUnavailableError(GENERATION_ERROR_MESSAGE, _describe(exc)) from None

    async def astream(self, prompt: Prompt) -> AsyncIterator[str]:
        """Yield the response to *prompt* piece by piece, as it is generated.

        Raises :class:`LLMUnavailableError` without a backend. A backend error
        mid-answer is raised, not swallowed: the caller must tell the user
        the answer is incomplete. The SDK timeout bounds each read only, so
        the whole answer is also bounded (``OPENAI_STREAM_MAX_SECONDS``): a
        backend trickling tokens forever would otherwise hold the connection.
        A reader that stops early (the visitor left) closes the upstream
        request, and the generation billed with it.
        """
        if self._client is None:
            raise LLMUnavailableError(UNAVAILABLE_MESSAGE, "no LLM backend")

        deadline = time.monotonic() + settings.openai_stream_max_seconds
        stream = await self._client.chat.completions.create(**self._request(prompt, True))
        guard = StreamGuard()
        try:
            async for chunk in stream:
                if time.monotonic() > deadline:
                    raise LLMUnavailableError(GENERATION_ERROR_MESSAGE, "stream exceeded its time budget")
                piece = chunk.choices[0].delta.content if chunk.choices else None
                if piece:
                    out = guard.push(piece)
                    if out:
                        yield out
                    if guard.stopped:
                        # Closing the stream (finally) stops the generation.
                        logger.warning("LLM stream stopped: repetition loop")
                        break
            tail = guard.flush()
            if tail:
                yield tail
            if not guard.emitted:
                # Nothing but an instruction echo: no answer to show.
                raise LLMUnavailableError(GENERATION_ERROR_MESSAGE, "empty answer")
        finally:
            await stream.close()

    @property
    def is_available(self) -> bool:
        """Return True when an LLM backend is ready."""
        return self._client is not None


# Module-level singleton
llm_service = LLMService()
