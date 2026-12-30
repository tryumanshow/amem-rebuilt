"""Local models through LiteLLM and Ollama (§4.2). The completion function is a recorder."""

import json
from types import SimpleNamespace

import pytest
from helpers_overlap_p2 import NO_EVOLUTION, AngleEncoder, mark

LOCAL_MODELS = ["ollama/qwen2.5:1.5b", "ollama/qwen2.5:3b", "ollama/llama3.2:1b", "ollama/llama3.2:3b"]
REPLIES = {
    "NoteAnalysis": {"keywords": ["speech"], "context": "Someone spoke.", "tags": ["talk"]},
    "LinkDecision": {"suggested_connections": []},
    "EvolutionDecision": NO_EVOLUTION,
    "AnswerReply": {"answer": "photography"},
}


class Part(SimpleNamespace):
    """LiteLLM objects allow both `part.name` and `part["name"]`."""

    def __getitem__(self, name):
        return getattr(self, name)

    def get(self, name, default=None):
        return getattr(self, name, default)


class Recorder:
    """Stands in for `litellm.completion` and answers in the form the call asks for."""

    def __init__(self):
        self.calls = []

    def __call__(self, model, messages, **options):
        self.calls.append({"model": model, "messages": messages, **options})
        fields = find_fields(options.get("response_format"))
        text = next((json.dumps(reply) for reply in REPLIES.values() if set(reply) == fields), "")
        message = Part(role="assistant", content=text, refusal=None, tool_calls=None)
        return Part(
            model=model,
            choices=[Part(index=0, finish_reason="stop", message=message)],
            usage=Part(prompt_tokens=17, completion_tokens=5, total_tokens=22),
        )


def find_fields(form):
    """Field names of the JSON schema inside a response format, wherever it is nested."""
    if not isinstance(form, dict):
        return set()
    if isinstance(form.get("properties"), dict):
        return set(form["properties"])
    return next((fields for fields in map(find_fields, form.values()) if fields), set())


def build_request(reply_name, step):
    from amem.language import replies
    from amem.language.contracts import ModelRequest

    schema = replies.response_schema(getattr(replies, reply_name))
    return ModelRequest(step=step, prompt="Say what you heard.", note_ids=(), response_schema=schema)


@pytest.mark.parametrize("model_name", LOCAL_MODELS)
def test_ollama_model_is_called_through_litellm(model_name, monkeypatch):
    """Without a function of our own the call goes to `litellm.completion`."""
    # "local instantiation using Ollama , with LiteLLM"
    import litellm

    from amem.providers.litellm_model import LiteLLMModel

    recorder = Recorder()
    monkeypatch.setattr(litellm, "completion", recorder)
    reply = LiteLLMModel(model_name).complete(build_request("AnswerReply", "answer"))
    assert [call["model"] for call in recorder.calls] == [model_name]
    assert "Say what you heard." in recorder.calls[0]["messages"][-1]["content"]
    assert json.loads(reply.text) == {"answer": "photography"}
    assert reply.model_name == model_name
    assert (reply.input_tokens, reply.output_tokens) == (17, 5)


def test_unreachable_server_is_a_call_error():
    """An Ollama server that is not running gives the error of the package."""
    # "local instantiation using Ollama , with LiteLLM"
    import litellm

    from amem.notes.errors import ModelCallError
    from amem.providers.litellm_model import LiteLLMModel

    def refuse(*args, **options):
        raise litellm.APIConnectionError("connection refused", llm_provider="ollama", model=LOCAL_MODELS[0])

    with pytest.raises(ModelCallError):
        LiteLLMModel(LOCAL_MODELS[0], completion=refuse).complete(build_request("AnswerReply", "answer"))


@pytest.mark.parametrize(
    ("reply_name", "step"),
    [
        ("NoteAnalysis", "analysis"),
        ("LinkDecision", "link"),
        ("EvolutionDecision", "evolution"),
        ("AnswerReply", "answer"),
    ],
)
def test_schema_goes_to_litellm(reply_name, step):
    """The call carries the JSON schema of the reply as its response format."""
    # "LiteLLM managing structured output generation"
    from amem.providers.litellm_model import LiteLLMModel

    recorder = Recorder()
    reply = LiteLLMModel(LOCAL_MODELS[0], completion=recorder).complete(build_request(reply_name, step))
    assert find_fields(recorder.calls[0]["response_format"]) == set(REPLIES[reply_name])
    assert json.loads(reply.text) == REPLIES[reply_name]


def test_every_call_of_the_memory_is_structured():
    """Two notes and a question on a local model: no call leaves the form open."""
    # "LiteLLM managing structured output generation"
    from amem.memory.agentic_memory import AgenticMemory
    from amem.providers.litellm_model import LiteLLMModel

    recorder = Recorder()
    encoder = AngleEncoder({"one": 0, "two": 20, "query": 10})
    memory = AgenticMemory(LiteLLMModel(LOCAL_MODELS[0], completion=recorder), encoder)
    for name in ("one", "two"):
        memory.add(f"{mark(name)} spoke", "10:00 am on 1 May, 2023")
    assert memory.answer(f"{mark('query')} ?").text == "photography"
    asked = [find_fields(call.get("response_format")) for call in recorder.calls]
    assert all(asked)
    assert {frozenset(fields) for fields in asked} == {frozenset(reply) for reply in REPLIES.values()}
    assert memory.usage.calls == len(recorder.calls)
    assert memory.usage.input_tokens == 17 * len(recorder.calls)
    assert memory.usage.output_tokens == 5 * len(recorder.calls)
