# amem
<!-- generated:begin -->
English | [Korean](README.ko.md)

![Title card of the paper](assets/card.png)

Unofficial implementation of "A-MEM: Agentic Memory for LLM Agents" ([arXiv 2502.12110](https://arxiv.org/abs/2502.12110)) by [tryumanshow](https://github.com/tryumanshow).

amem is a memory for language model agents. It writes a note for every interaction and links it to related notes. When newer notes change the meaning of older ones, it rewrites the older notes.

## Results

**The paper's main claim, that the memory gives accurate answers while reading little, did not show in our measurement.** On questions with an answer, this code by default scores about as high as the paper reports, but it reads 11 times as many tokens. When limited to about the paper's token count, it scores 31.0, against 39.1 in the paper. The authors' code scores 30.6 when it also retrieves 10 notes.

| Compared with other methods | F1, 389 questions with an answer | F1, 111 questions without one | Input tokens per question |
|---|---|---|---|
| Paper: its memory | 39.1 |  | 2,520 |
| Paper: no memory, whole conversation in the prompt | 29.9 |  | 16,910 |
| **This memory, default** | 40.3 | 35.2 | 28,181 |
| Our run: no memory, whole conversation in the prompt | 32.9 | 28.0 | 16,145 |
| The authors' code | 35.5 | 45.9 | 11,582 |
| The authors' code, with 10 retrieved notes | 30.6 | 63.9 | 2,747 |

- **On questions with an answer, the default scored highest of the four setups that we ran for this table.** It scored 7.3 points above the whole conversation (95% interval +4.6 to +10.0) and 4.8 above the authors' code (+1.8 to +7.7). It also read the most. On questions without an answer, it scored lower than the authors' code: 35.2 against 45.9. The paper's two cells for these questions are empty because they cannot be compared: its evaluation counted a false answer as correct, and we count "not mentioned" as correct ([scores in both ways](MEASUREMENTS.md#questions-without-an-answer)).

| When it reads less | F1, 389 questions with an answer | F1, 111 questions without one | Input tokens per question |
|---|---|---|---|
| **This memory, default** | 42.6 | 35.2 | 28,181 |
| With the authors' limit on linked notes ([how](USING.md#authors-code)) | 38.4 | 41.4 | 14,896 |
| With that limit and 10 retrieved notes | 31.0 | 57.6 | 3,476 |

This table is from a different day than the first one. We asked the same memory the same questions again, and the default scored 2.4 points higher than in the first table.
- **The default reads so much because it adds every linked note.** That is about 204 notes, on top of the 40 to 50 that match the question. The paper names no limit on linked notes. The authors' code has one, which leaves about 85. **With that limit, the score drops by 4.2 points** (-6.6 to -1.9). With the limit and only 10 matching notes, it drops by 11.6 (-14.6 to -8.6). With 10 notes, the model saw all the evidence for 178 of 387 questions instead of 350, and [the 172 that lost some scored 22.0 points lower](MEASUREMENTS.md#with-a-limit-on-linked-notes). Part of the high score therefore comes from reading more.
- **Reading more makes the memory worse at saying that there is no answer.** For these questions, the model chooses between "not mentioned in the conversation" and a plausible false answer. By default, it gave the false answer to 73 of the 111 questions and said "not mentioned" for only 38. With 10 notes, it said so for 64. The default's lower score than the authors' code here is no longer certain once their limit is applied (measured on different days).
- Against the first table, which is from a different day: with the limit, the memory reads 8% less than the whole conversation on average and scores 5.5 points higher (+2.9 to +8.1). It scores 2.9 above the authors' code, but that interval includes 0 (-0.1 to +5.9). The default alone moved by 2.4 points between the two days.

- **Models:** we used `gpt-4o-mini`. The paper uses GPT-4o-mini, GPT-4o, Qwen2.5, Llama 3.2. The paper's rows are for GPT-4o-mini, so a different model hardly explains the gap to the paper. However, the paper does not give the version. **OpenAI shuts down `gpt-4o-mini` on January 14, 2027 ([schedule](https://developers.openai.com/api/docs/deprecations)). After that, these scores cannot be measured again with the same model.** The examples below use `gpt-6-luna`. We did not measure it, and its results can differ. We did not measure its other models. No model grades the answers. How capable the model is can affect the results.
- **Setup:** 3 conversations from LoCoMo, a benchmark of questions about long conversations. The paper does not print its answering prompt, so we used the prompt from the authors' code. The paper's score is closer to that of the authors' code with 40 to 50 retrieved notes, and its token count is closer to the one with 10. We do not know why. The memory was built once and queried on two days, one for each table.
- **In the paper:** GPT-4o-mini on all of LoCoMo, values from version 11 on arXiv.
- **Score:** F1 from 0 to 100. It measures how closely the words of the answer match the expected ones. The paper reports one F1 per question type. The first table shows their average, weighted by how many questions of each type we asked. Score differences are computed before rounding, so they can differ by 0.1 from what you get by subtracting the numbers in the tables.

[MEASUREMENTS.md](MEASUREMENTS.md) has all conditions and the detailed results.

## Run it

You need Python and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/tryumanshow/amem-rebuilt
cd amem-rebuilt
uv sync
```

### Without an API key

Save this as `without_model.py` in the repository root:

```python
"""Two memories that are linked, without a model: scripted replies take its place."""

import json

from amem import AgenticMemory
from amem.language.scripted import ScriptedModel, WordHashEncoder

REPLIES = {
    "analysis": {"keywords": ["photography"], "context": "Nora has a new hobby.", "tags": ["hobby"]},
    "link": {"suggested_connections": ["1"]},
    "evolution": {"should_evolve": False},
    "answer": {"answer": "photography"},
}

memory = AgenticMemory(ScriptedModel(lambda request: json.dumps(REPLIES[request.step])), WordHashEncoder())
memory.add("Nora says: I have started taking photos.", time="3 October, 2023")
memory.add("Nora says: One of my photos won a prize!", time="14 November, 2023")
print(memory.notes[0].links)
print(memory.answer("Which hobby did Nora start?", k=1).text)
```

Run it:

```bash
.venv/bin/python without_model.py
```

It prints:

```text
('2',)
photography
```

### With a real model

You need `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY` for Claude. The first run downloads a small local model. This example also needs:

```bash
uv sync --extra encoder --extra openai --extra anthropic
```

Save this as `with_model.py` in the repository root:

```python
"""Ask a real model what the memory holds, through the OpenAI API."""

from amem import AgenticMemory
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder

memory = AgenticMemory(OpenAIModel("gpt-6-luna"), SentenceEncoder())
memory.add("Nora says: I have started taking photos.", time="3 October, 2023")
memory.add("Nora says: One of my photos won a prize!", time="14 November, 2023")
print(memory.answer("Which hobby did Nora start?").text)
```

Run it:

```bash
.venv/bin/python with_model.py
```

It prints:

```text
Taking photos
```

We ran this once with the real model from a fresh clone (`gpt-6-luna` through the OpenAI API, 2027-01-01). Model output can differ from run to run. It also ran once with `claude-haiku-5-5` through the Claude API, with these lines instead: `from amem.providers.anthropic_model import AnthropicModel`, `memory = AgenticMemory(AnthropicModel("claude-haiku-5-5"), SentenceEncoder())` Not tested: `codex exec` (`CodexModel`, requires the `codex` command, signed in), local and other models (`LiteLLMModel`, requires the `litellm` extra); `claude -p` (`ClaudeCodeModel`, requires the `claude` command, signed in). This example ran with it before the last changes. It has not been run since.

The option that runs `claude -p` uses your own Claude sign-in. It is for personal research only: a product, a service or other people's requests need an API key ([terms](https://code.claude.com/docs/en/legal-and-compliance)). You can measure this again: Speed of adding and searching notes, with 10,000 notes. The commands and their cost are in [REPLICATION.md](REPLICATION.md#measure-again).

## Use it in your own code

You do not need a copy of this repository. In your own project:

```bash
uv add "amem[encoder,openai] @ git+https://github.com/tryumanshow/amem-rebuilt"
```

Search the memory before your agent answers, and store the turn afterwards. This requires `OPENAI_API_KEY`. Save this as `my_agent.py` in your project:

```python
"""Put the memory around your own function: look something up before the answer, store the turn after it."""

from datetime import UTC, datetime

from amem import AgenticMemory, SqliteNoteStore
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder


def my_agent(prompt: str) -> str:
    """Your own code goes here. This stand-in only shows what it was given."""
    print(prompt)
    return "I see."


def chat(memory: AgenticMemory, question: str) -> str:
    notes = "\n".join(f"- {found.note.content}" for found in memory.retrieve(question, k=5))
    answer = my_agent(f"{question}\nNotes:\n{notes}")
    memory.add(f"User: {question} Assistant: {answer}", time=f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
    return answer


memory = AgenticMemory(OpenAIModel("gpt-6-luna"), SentenceEncoder(), SqliteNoteStore("agent.db"))
chat(memory, "I have a border collie called Rex.")
chat(memory, "What breed is my dog?")
```

Run it:

```bash
.venv/bin/python my_agent.py
```

It prints:

```text
I have a border collie called Rex.
Notes:

What breed is my dog?
Notes:
- User: I have a border collie called Rex. Assistant: I see.
```

- **Keep it after a restart:** `SqliteNoteStore` writes every note to the file immediately. When you open the same file again, the notes are still there. Several processes can use one file.
- **Your own model:** pass another class from the [table of models](USING.md#models), or your own object with a `complete(request)` method.
- **[`examples/agent_memory.py`](examples/agent_memory.py):** two functions for any agent: call `recall` before the answer and `store` after it. `store` calls the model up to 3 times and took 3 to 12 seconds in six calls with `gpt-6-luna`, so run it where nobody has to wait for it.
- **[`examples/claude_code_hook.py`](examples/claude_code_hook.py):** calls these two functions from Claude Code hooks. The lookup adds 5 to 6 seconds to every prompt, because each hook starts a new process and loads the local model. [Setting it up](USING.md#agent). There is no MCP server.

[USING.md](USING.md) has the details.

## How it works

| Step | What the code does | Code | Test |
|---|---|---|---|
| Note construction (§3.1) | The model writes keywords, tags and one sentence of context. These three are embedded together with the content. | [`AgenticMemory._construct_note`](src/amem/memory/agentic_memory.py#L319-L333) | [note joins the interaction and the understanding of the model](tests/spec/test_agentic_memory.py#L285-L294) |
| Link generation (§3.2) | The model gets the 10 most similar notes and picks which ones to link. | [`link_notes`](src/amem/memory/_note_changes.py#L19-L41) | [links follow the decision of the model](tests/spec/test_agentic_memory.py#L39-L47) |
| Memory evolution (§3.3) | One more call can add links, replace the new note's tags, and rewrite the context, tags and keywords of its neighbors. The neighbors are then embedded again. | [`evolve_notes`](src/amem/memory/_note_changes.py#L44-L72) | [stored notes change only when the model decides](tests/spec/test_agentic_memory.py#L50-L65) |
| Retrieval (§3.4) | Returns the k most similar notes and the notes linked to them. | [`AgenticMemory.retrieve`](src/amem/memory/agentic_memory.py#L216-L236) | [linked notes follow the most similar ones](tests/spec/test_agentic_memory_p4.py#L238-L261) |

## Architecture

- **Modular monolith:** one library that runs inside your process, with a folder for each part ([`AgenticMemory`](src/amem/memory/agentic_memory.py#L101-L435)).
- **Ports and adapters:** the memory knows only contracts for the model, the encoder and the store, and a class for each provider fulfils them ([`LanguageModel`](src/amem/language/contracts.py#L80-L92), [`OpenAIModel`](src/amem/providers/openai_model.py#L30-L64)).
- **Direction of imports**, from left to right only, checked by a test: `demo` → `providers`, `metrics`, `memory` → `settings`, `language`, `stores` → `notes`. The contract for stores is in the same folder as the stores. `AgenticMemory` also does accounting and logging, which a review suggested to move out. We wrote the reasons below down only after the design was fixed.

| Choice | Why | What we did not choose | What it costs | Whose reason |
|---|---|---|---|---|
| Notes live in one SQLite file, or only in the process. | There is no server to run. A new note and the notes it changes are saved together or not at all. | A vector database that runs as a service. | Every search compares all notes, so it gets slower as notes are added. | ours |
| Each write checks a revision number. If someone else wrote first, the `add` starts again. | A new note can change older notes, so two writers could overwrite each other. | A lock on the file while the model answers. | After a conflict, an `add` can call the model again. | ours |
| What the authors' code does differently is in one module, `official.py`. | The default follows the paper, and you can still run the authors' way. | A switch inside each step. | Some steps exist twice, and both versions need upkeep. | ours |

## Where the paper is unclear, and what we chose

| The paper | Our choice | Why |
|---|---|---|
| Eq. 7 makes one call per neighbor, but the printed reply contains lists that cover all neighbors. | One call covers all neighbors. We match the lists by position. | The printed prompt is more specific than the equation. |
| The paper does not say what to do when the reply has fewer updates than there are neighbors. | We apply updates in order, and the first goes to the nearest neighbor. Some can therefore reach the wrong note. To leave the neighbors unchanged instead, set `MemorySettings(neighbor_updates="complete_only")`. | The reply does not say which neighbor an update is for. `gpt-4o-mini` returned too few updates in about 9 of 10 `add` calls. We did not measure the effect on accuracy. |
| The paper does not say whether a link is known to both linked notes. | We store a link on both notes, so retrieving either one also returns the other. | The paper calls related memories interconnected. |
| The paper does not print the prompt that answers a question. | We wrote our own prompt. The results above use the one from the authors' code instead. | The paper prints only how the notes are laid out in the prompt. We did not measure our prompt. |

## Limitations and open defects

- Open defects: 3 (low 3), counted by cause. Each one has a failing test that proves it.
  - (low) The paper asks for at least 3 keywords and 3 tags. This code accepts a reply with 1 or 2. **Why it is so:** `add` does not call the model again, so rejecting the reply would lose the turn. **What it means for you:** Such a note has fewer words that a search can match. In the memories that we measured, 65 of 1,297 notes had fewer than 3 of one kind.
  - (low) The paper prints six fields for the evolution reply. If the reply says not to evolve, this code accepts it without the other fields. **Why it is so:** Such a reply changes nothing, so the missing fields would not be used. A reply that says to evolve needs all six. **What it means for you:** None that we know of. The new note is stored, and the other notes do not change.
  - (low) The model that picks the links does not see the new note's tags. The paper wants links between notes that share attributes. **Why it is so:** The prompt printed in the paper has no field for these tags. Adding them would also change the prompt that we measured. **What it means for you:** The model can miss a connection that shows only in the tags. It still sees the content, keywords and context.
- Since the last change of the code, real models were tried with the example above (`gpt-6-luna` through the OpenAI API, `claude-haiku-5-5` through the Claude API), not with everything that the code can do.
- None of the paper's 96 result rows was measured under the paper's conditions.
- You cannot reproduce the F1 results with a command from this repository. The program that asked the questions is not included.
- Linked notes do not count toward `k`, as in the paper. A question can therefore cost more tokens than the whole conversation, as it did above.
- Search compares the query with every note, so it gets slower as you add notes. A memory adds only one note at a time, because each note is compared with the ones before it.
- If the process dies right after storing a note, the caller cannot know that the note was stored. Adding the interaction again stores it twice.
- Everything you store is sent to the language model you choose. As in any prompt, stored text can try to steer the model.

[REPLICATION.md](REPLICATION.md) lists how every statement of the paper was checked, all numbers and all open remarks. The license is [MIT](LICENSE); [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) names what comes from others.

<!-- generated:end -->
