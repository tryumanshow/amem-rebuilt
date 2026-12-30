"""Puts scripted answers in the place of the real model and the encoder, for the examples of the README."""

import json
from unittest import mock

from amem.language.contracts import ModelRequest
from amem.language.scripted import ScriptedModel, WordHashEncoder
from amem.providers import openai_model, sentence_encoder

# What real models replied when the examples were run once with them: gpt-4o-mini to the question, claude-haiku-5-5
# to the rest. The analyses are shortened.
PHOTOS = {
    "keywords": ["photography", "starting a new hobby", "taking photos"],
    "context": "The speaker has recently begun taking photos.",
    "tags": ["personal memory", "hobby and lifestyle", "photography"],
}
DOG = {
    "keywords": ["border collie", "pet ownership", "dog", "Rex"],
    "context": "The user states they own a border collie named Rex, and the assistant briefly acknowledges it.",
    "tags": ["pets and animals", "personal memory", "conversational exchange"],
}
EVOLUTION = {
    "should_evolve": True,
    "actions": ["strengthen"],
    "suggested_connections": ["1"],
    "tags_to_update": ["photography", "creative achievement", "personal memory"],
    "new_context_neighborhood": [],
    "new_tags_neighborhood": [],
}
REPLIES = {
    "link": {"suggested_connections": ["1"]},
    "evolution": EVOLUTION,
    "answer": {"answer": "I have started taking photos."},
}


def write_reply(request: ModelRequest) -> str:
    """Reply to the example that this prompt belongs to."""
    analysis = DOG if "my dog" in request.prompt or "border collie" in request.prompt else PHOTOS
    return json.dumps(REPLIES.get(request.step, analysis))


mock.patch.object(openai_model, "OpenAIModel", lambda model_name: ScriptedModel(write_reply)).start()
mock.patch.object(sentence_encoder, "SentenceEncoder", WordHashEncoder).start()
