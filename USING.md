# Using amem

English | [Korean](USING.ko.md)

## Models <a id="models"></a>

All are in `amem.providers`:

| Model | Class | Needs |
|---|---|---|
| GPT, OpenAI API | `openai_model.OpenAIModel("gpt-6-luna")` | extra `openai`, `OPENAI_API_KEY` |
| Claude, Claude API | `anthropic_model.AnthropicModel("claude-haiku-5-5")` | extra `anthropic`, `ANTHROPIC_API_KEY` |
| Claude, your own login | `claude_code_model.ClaudeCodeModel("claude-haiku-5-5")` | the `claude` command, logged in |
| GPT, your own login | `codex_model.CodexModel("gpt-6-sol")` | the `codex` command, logged in |
| Local and other models | `litellm_model.LiteLLMModel("ollama_chat/llama3.2:1b")` | extra `litellm` |

Use the `claude` and `codex` commands for personal research only. A product, a service or requests from other people need an API key ([terms](https://code.claude.com/docs/en/legal-and-compliance)). The commands run without tools and without your settings. If a stored text names a file, such as `@notes.txt`, that file is not opened.

The language model can also be any object with `complete(request)`, and the encoder any object with `name` and `encode(texts)`, as in the first example of the [README](README.md#without-an-api-key).

A model call that fails for a temporary reason is tried 4 times. Change this with `LiteLLMModel(name, timeout_seconds=..., max_retries=...)`. The OpenAI client has its own arguments.

## Give it to an agent, before and after every answer <a id="agent"></a>

[`examples/agent_memory.py`](examples/agent_memory.py) holds two functions that work with any framework. Copy the file into your project.

```python
"""Two functions for any agent: `recall` before an answer and `store` after it."""

from datetime import UTC, datetime
from pathlib import Path

from amem import AgenticMemory, SqliteNoteStore
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder


def open_agent_memory(file: Path) -> AgenticMemory:
    """Open the memory in a file, which keeps it after a restart. Choose your own model here."""
    return AgenticMemory(OpenAIModel("gpt-6-luna"), SentenceEncoder(), SqliteNoteStore(file))


def recall(memory: AgenticMemory, question: str, max_characters: int = 8000) -> str:
    """Find what to put into the prompt. It calls no language model.

    The notes come best first, and those over the limit are left out: a note brings all its linked notes along.
    """
    lines: list[str] = []
    for found in memory.retrieve(question):
        line = f"- {found.note.time}: {found.note.content}"
        if sum(map(len, lines)) + len(lines) + len(line) > max_characters:
            break
        lines.append(line)
    return "\n".join(lines)


def store(memory: AgenticMemory, question: str, answer: str) -> None:
    """Remember one turn. It calls the language model up to 3 times, so do not let the user wait for it."""
    memory.add(f"User: {question}\nAssistant: {answer}", time=f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
```

- Call `recall` before the answer and put the text it returns into the prompt. It calls no language model. In a program that keeps running it took 0.04 seconds.
- Call `store` after the answer. It took 3 to 12 seconds in six calls with `gpt-6-luna`, so run it in the background or from a queue.
- Every matching note brings the notes linked to it. `max_characters` keeps the prompt short and leaves out the notes that match least.
- The memory stores every turn, including a turn without useful content. If such notes get in the way, store only the turns worth keeping.

### Claude Code hooks

[`examples/claude_code_hook.py`](examples/claude_code_hook.py) calls the two functions from [hooks](https://code.claude.com/docs/en/hooks). Install the package with the extras `encoder` and `openai`, as the [README](README.md#use-it-in-your-own-code) shows, and start Claude Code with `OPENAI_API_KEY` set. The lookup needs the key too, because it opens the memory with the model, but it calls no model. Copy the file into the top folder of your project, next to `agent_memory.py`, and put this into `.claude/settings.json` of that project:

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.venv/bin/python",
            "args": ["${CLAUDE_PROJECT_DIR}/claude_code_hook.py", "before"],
            "timeout": 60
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.venv/bin/python",
            "args": ["${CLAUDE_PROJECT_DIR}/claude_code_hook.py", "after"]
          }
        ]
      }
    ]
  }
}
```

- **Before the answer:** `UserPromptSubmit` looks up the prompt and hands what it finds to Claude. This took 5 to 6 seconds on a busy laptop, because every hook starts a new process and loads the local model. Claude waits for it. After `timeout` seconds, Claude Code goes on without the memory.
- **After the answer:** `Stop` starts a separate process and returns in less than 0.1 seconds. The turn was stored about 9 seconds later. A question asked before that does not find the turn yet.
- **If something fails:** Claude goes on without the memory, and the reason is in `.claude/memory/errors.log`.
- Your prompts and Claude's last answers are stored in `.claude/memory` without encryption. Add that folder to `.gitignore`, and do not use the hooks where you type passwords or keys.
- It needs macOS or Linux. Your prompts and Claude's last answers also go to the model that you choose in `agent_memory.py`, here the OpenAI API.
- There is no MCP server.

## A demo with a file

```bash
uv run python -m amem.demo.conversation
```

It runs without a key or network access. It stores three conversation turns in a SQLite file. Then a second memory object answers a question from that file.

## Settings and calls

- `add` makes up to 3 model calls. If one fails, nothing is stored. Calling the same `add` again requests only the missing replies.
- `retrieval_k(model_name, category)` returns the k from Table 8.
- `MemorySettings(variant=...)` turns off evolution, or both links and evolution, as in the ablation in Table 3.
- `amem.metrics` implements the scores from Appendix A.2: F1, BLEU-1, ROUGE-L, ROUGE-2, METEOR and SBERT similarity.
- `retrieval_k` knows only the model names in Table 8, such as `GPT-4o-mini`. Any other name returns 10 and logs a warning.
- If another process adds a note in the meantime, `add` starts again with the current notes. Replies that still fit are not requested twice.
- Settings can change between two runs on one store. They affect how new notes are made, not how old ones are read.
- The paper does not define forgetting. `delete(note_id)` removes a wrong note and the links to it, but changes that note already made to other notes stay.
- The encoder from the paper truncates long texts. For a long interaction, the vector may be missing the keywords and context.

## Follow the authors' code <a id="authors-code"></a>

This package follows the paper. To get the behavior of the authors' code instead, change one argument. That code lives in `amem.memory.official`:

```python
from amem import open_memory

# The model and the encoder of the example above.
capped_memory = open_memory(ScriptedModel(write_reply), WordHashEncoder(), fidelity="official_links")
```

| `fidelity` | What changes |
|---|---|
| `"paper"` (default) | Nothing. This is the same as `AgenticMemory(...)`. |
| `"official_links"` | Only which linked notes are returned with an answer. Each of the k notes is followed by the notes it points to, until there are about k linked ones. After that, each further note still brings one. In our measurement this left 85 linked notes per question instead of 204. |
| `"official"` | Everything below. |

With `"official"`:

- Links and evolution share one call, which uses the prompt from the authors' code. The call is made for the first note too.
- A new note is compared with 5 notes instead of 10. The search uses only its content.
- The analysis leaves out the time. The embedded text has labels and a different order.
- Only the new note stores its links. Keywords do not evolve, and an empty tag list removes the tags.
- Embeddings are updated after every 100 evolutions instead of immediately.
- For a question, the model first writes keywords, and the search uses those.

On the comparison inputs in `diff/cases`, `"official"` builds and retrieves the same notes as the authors' code, except that equally similar notes may come in a different order.

It is not a line-by-line copy of their code. `answer` keeps this package's prompt. A link to a position without a note is dropped here. Their code keeps the position, which can lead to a later note or stop a search with an error.

For ROUGE-2 as their code reports it, use `amem.metrics.official_scores.official_rouge_2`.

## Smaller choices <a id="smaller-choices"></a>

What we chose where the paper is unclear, beside the choices in the README:

- The printed link prompt does not specify a reply format. We add one line after it that asks for the ids of the notes to link.
- §3.3 lets keywords evolve, but the printed evolution reply has no field for them. We add one instruction after the prompt. It asks for that field, for one entry per neighbor, and for `update_neighbor` among the actions.
- We apply `tags_to_update` to the new note, because the neighbors have their own list.
- The paper calls its templates system prompts. We send each prompt as one user message, which every chat service accepts.
- The prompt lists the actions `merge` and `prune` without defining them. They change nothing.
- A reply with no keywords, no tags or no context is an error. So are blank words, actions the prompt does not name, and a decision to evolve that leaves out one of the fields the paper prints. An empty list of actions changes nothing. Fewer than the 3 keywords and tags in the prompt are accepted.
