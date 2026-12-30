"""`python -m amem.demo.real_models --model gpt-4o-mini`: the conversation of the demo with a real model."""

import argparse
from collections.abc import Callable, Mapping

from amem.demo.conversation import REFERENCE, run_conversation
from amem.language.contracts import LanguageModel, TextEncoder
from amem.memory.agentic_memory import AgenticMemory
from amem.metrics.meteor import Lexicon, meteor
from amem.metrics.semantic import sbert_similarity
from amem.providers.anthropic_model import AnthropicModel
from amem.providers.claude_code_model import ClaudeCodeModel
from amem.providers.codex_model import CodexModel
from amem.providers.litellm_model import LiteLLMModel
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder
from amem.providers.wordnet_lexicon import WordNetLexicon
from amem.stores.note_store import InMemoryNoteStore

__all__ = ["main", "run_with_scores"]


WAYS: Mapping[str, Callable[[str], LanguageModel]] = {
    "openai": OpenAIModel,
    "anthropic": AnthropicModel,
    "litellm": LiteLLMModel,
    "claude-code": ClaudeCodeModel,
    "codex": CodexModel,
}


def _choose_way(model_name: str) -> str:
    """Claude goes to its own API, a name with a provider in front through LiteLLM, any other to OpenAI."""
    if model_name.startswith("claude-"):
        return "anthropic"
    return "litellm" if "/" in model_name else "openai"


def run_with_scores(model: LanguageModel, encoder: TextEncoder, lexicon: Lexicon) -> None:
    """Run the conversation and print the two scores that need word lists or an encoder.

    Args:
        model: The language model.
        encoder: The text encoder.
        lexicon: Stems and synonyms for METEOR.
    """
    store = InMemoryNoteStore()
    answer_text = run_conversation(lambda: AgenticMemory(model, encoder, store))
    print(f"  METEOR: {meteor(answer_text, REFERENCE, lexicon):.2f}")
    print(f"  SBERT similarity: {sbert_similarity(answer_text, REFERENCE, encoder):.2f}")


def main() -> None:
    """Read the name of the model from the command line and run the conversation with it."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="gpt-4o-mini, or with a provider: ollama_chat/llama3.2:1b")
    parser.add_argument(
        "--via",
        choices=WAYS,
        help="how to reach the model; claude-code and codex use your own sign-in and are for personal research only",
    )
    arguments = parser.parse_args()
    model = WAYS[arguments.via or _choose_way(arguments.model)](arguments.model)
    run_with_scores(model, SentenceEncoder(), WordNetLexicon())


if __name__ == "__main__":
    main()
