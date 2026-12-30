import functools
from types import SimpleNamespace
from typing import Any

import litellm
import openai
import pytest
from chat_server import make_completion, run_chat_server

from amem.language.contracts import LanguageModel, ModelRequest
from amem.language.replies import LinkDecision, response_schema
from amem.notes.errors import ModelCallError, ModelReplyError
from amem.providers.litellm_model import LiteLLMModel
from amem.providers.openai_model import OpenAIModel

REQUEST = ModelRequest("link", "which ones?", ("1",), response_schema(LinkDecision))
ERROR = {"error": {"message": "no", "type": "x", "code": None}}


def make_openai(url: str, timeout: float = 5.0, max_retries: int = 2) -> LanguageModel:
    client = openai.OpenAI(api_key="none", base_url=url, timeout=timeout, max_retries=max_retries)
    return OpenAIModel("gpt-4o-mini", client)


def make_litellm(url: str, **limits: Any) -> LanguageModel:
    completion = functools.partial(litellm.completion, api_base=url, api_key="none")
    return LiteLLMModel("openai/some-model", completion, **limits)


def make_ollama(url: str, **limits: Any) -> LanguageModel:
    completion = functools.partial(litellm.completion, api_base=url.removesuffix("/v1"))
    return LiteLLMModel("ollama_chat/some-model", completion, **limits)


@pytest.mark.parametrize("make_model", [make_openai, make_litellm])
def test_schema_is_sent_and_tokens_are_read(make_model: Any) -> None:
    with run_chat_server((200, make_completion('{"suggested_connections": []}'))) as server:
        reply = make_model(server.url).complete(REQUEST)
    assert reply.text == '{"suggested_connections": []}'
    assert (reply.input_tokens, reply.output_tokens) == (11, 5)
    sent = server.bodies[0]
    assert sent["messages"] == [{"role": "user", "content": "which ones?"}]
    assert sent["response_format"]["json_schema"]["strict"] is True
    assert sent["response_format"]["json_schema"]["schema"] == response_schema(LinkDecision)


def test_ollama_model_gets_the_schema() -> None:
    answer = {
        "model": "llama3.2:1b",
        "message": {"role": "assistant", "content": '{"suggested_connections": ["1"]}'},
        "done": True,
        "done_reason": "stop",
        "prompt_eval_count": 7,
        "eval_count": 3,
    }
    with run_chat_server((200, answer)) as server:
        call = functools.partial(litellm.completion, api_base=server.url.removesuffix("/v1"))
        reply = LiteLLMModel("ollama_chat/llama3.2:1b", call).complete(REQUEST)
    assert reply.text == '{"suggested_connections": ["1"]}'
    assert (reply.input_tokens, reply.output_tokens) == (7, 3)
    assert server.bodies[0]["format"]["required"] == ["suggested_connections"]


@pytest.mark.parametrize("make_model", [make_openai, make_litellm])
@pytest.mark.parametrize(
    "answer",
    [
        make_completion(None),
        make_completion(" "),
        make_completion("{", "length"),
        make_completion("{", "content_filter"),
    ],
    ids=["missing", "blank", "cut off", "filtered"],
)
def test_no_usable_reply_is_an_error(answer: dict[str, Any], make_model: Any) -> None:
    with run_chat_server((200, answer)) as server, pytest.raises(ModelReplyError):
        make_model(server.url).complete(REQUEST)
    assert len(server.bodies) == 1


@pytest.mark.parametrize("make_model", [make_openai, make_litellm])
@pytest.mark.parametrize("answer", [make_completion(None), make_completion("{", "length")], ids=["missing", "cut off"])
def test_a_rejected_reply_says_what_it_cost(answer: dict[str, Any], make_model: Any) -> None:
    with run_chat_server((200, answer)) as server, pytest.raises(ModelReplyError) as caught:
        make_model(server.url).complete(REQUEST)
    assert (caught.value.input_tokens, caught.value.output_tokens) == (11, 5)


def test_declined_or_missing_choice_is_an_error() -> None:
    for answer in (make_completion(None, refusal="cannot help"), {**make_completion("x"), "choices": []}):
        with run_chat_server((200, answer)) as server, pytest.raises(ModelReplyError):
            make_openai(server.url).complete(REQUEST)


@pytest.mark.parametrize("make_model", [make_openai, make_litellm])
def test_prod_retry_passing_failures_only(make_model: Any) -> None:
    with run_chat_server((503, ERROR), (200, make_completion("{}"))) as server:
        assert make_model(server.url).complete(REQUEST).text == "{}"
    assert len(server.bodies) == 2
    with run_chat_server((400, ERROR)) as server, pytest.raises(ModelCallError):
        make_model(server.url).complete(REQUEST)
    assert len(server.bodies) == 1


def test_prod_timeout_openai() -> None:
    answer = make_completion("{}")
    with run_chat_server((200, answer), delay_seconds=1.0) as server, pytest.raises(ModelCallError):
        make_openai(server.url, timeout=0.1, max_retries=0).complete(REQUEST)


@pytest.mark.parametrize("make_model", [make_litellm, make_ollama])
def test_prod_retry_number_of_tries(make_model: Any) -> None:
    with run_chat_server((503, ERROR)) as server, pytest.raises(ModelCallError):
        make_model(server.url, max_retries=2).complete(REQUEST)
    assert len([body for body in server.bodies if "messages" in body]) == 3


@pytest.mark.parametrize("content", [123, ["a"], {"a": 1}])
def test_reply_of_another_type_is_a_reply_error(content: Any) -> None:
    message = SimpleNamespace(content=content, refusal=None)
    completion = SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])
    for answer in (completion, None):
        with pytest.raises(ModelReplyError):
            LiteLLMModel("m", lambda answer=answer, **arguments: answer).complete(REQUEST)


def test_prod_timeout_litellm() -> None:
    answer = make_completion("{}")
    with run_chat_server((200, answer), delay_seconds=1.0) as server, pytest.raises(ModelCallError):
        make_litellm(server.url, timeout_seconds=0.1, max_retries=0).complete(REQUEST)


def test_missing_key_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_ADMIN_KEY", raising=False)
    with pytest.raises(ModelCallError, match="OpenAI client"):
        OpenAIModel("gpt-4o-mini")


def test_prod_validation_models() -> None:
    with pytest.raises(ValueError, match="model_name"):
        OpenAIModel(" ", object())
    with pytest.raises(TypeError, match="client"):
        OpenAIModel("m", object())
    with pytest.raises(TypeError, match="completion"):
        LiteLLMModel("m", 3)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="request"):
        LiteLLMModel("m", print).complete("hello")  # type: ignore[arg-type]
