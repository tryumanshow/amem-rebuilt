# amem 사용법

[English](USING.md) | 한국어

## 모델 <a id="models"></a>

클래스는 모두 `amem.providers`에 있습니다.

| 모델 | 클래스 | 준비물 |
|---|---|---|
| GPT, OpenAI API | `openai_model.OpenAIModel("gpt-6-luna")` | extra `openai`, `OPENAI_API_KEY` |
| Claude, Claude API | `anthropic_model.AnthropicModel("claude-haiku-5-5")` | extra `anthropic`, `ANTHROPIC_API_KEY` |
| Claude, 본인 로그인 | `claude_code_model.ClaudeCodeModel("claude-haiku-5-5")` | 로그인한 `claude` 명령 |
| GPT, 본인 로그인 | `codex_model.CodexModel("gpt-6-sol")` | 로그인한 `codex` 명령 |
| 로컬 모델과 그 밖의 모델 | `litellm_model.LiteLLMModel("ollama_chat/llama3.2:1b")` | extra `litellm` |

`claude`와 `codex` 명령을 통한 호출은 개인 연구용으로만 쓰세요. 제품이나 서비스에 쓰거나 다른 사람의 요청을 처리하려면 API 키가 필요합니다([약관](https://code.claude.com/docs/en/legal-and-compliance)). 두 명령은 도구와 사용자 설정을 끈 상태로 실행됩니다. 저장된 글에 `@notes.txt` 같은 파일 이름이 들어 있어도 해당 파일을 열지 않습니다.

언어 모델과 인코더는 직접 만든 객체로 바꿀 수 있습니다. 언어 모델에는 `complete(request)`가, 인코더에는 `name`과 `encode(texts)`가 있으면 됩니다. [README](README.ko.md#api-키-없이)의 첫 예제가 이렇게 합니다.

모델 호출이 일시적인 이유로 실패하면 최대 4번까지 시도합니다. 이 설정은 `LiteLLMModel(name, timeout_seconds=..., max_retries=...)`로 바꿀 수 있습니다. OpenAI 클라이언트는 자체 인자를 씁니다.

## 에이전트의 답변 전후에 넣기 <a id="agent"></a>

[`examples/agent_memory.py`](examples/agent_memory.py)에는 특정 프레임워크에 묶이지 않는 함수 두 개가 있습니다. 이 파일을 내 프로젝트에 복사합니다.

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

- 답변 전에 `recall`을 부르고, 돌려받은 글을 프롬프트에 넣습니다. 언어 모델은 호출하지 않습니다. 계속 켜져 있는 프로그램에서는 0.04초 걸렸습니다.
- 답변 후에 `store`를 부릅니다. `gpt-6-luna`로 6번 재 보니 3~12초 걸렸으므로 백그라운드나 작업 큐에서 실행하세요.
- 질문과 맞는 노트는 연결된 노트를 함께 데려옵니다. `max_characters`가 프롬프트의 길이를 제한하고, 관련이 가장 적은 노트부터 뺍니다.
- 별 내용이 없는 대화도 모두 저장합니다. 이런 노트가 방해가 되면 남길 만한 대화만 저장하세요.

### Claude Code 훅

[`examples/claude_code_hook.py`](examples/claude_code_hook.py)는 이 두 함수를 [훅](https://code.claude.com/docs/en/hooks)에서 부릅니다. 먼저 [README](README.ko.md#내-코드에-넣기)에 나온 대로 패키지를 extra `encoder`, `openai`와 함께 설치하고, `OPENAI_API_KEY`를 설정한 상태로 Claude Code를 시작합니다. 답변 전에 찾기만 할 때도 모델을 지정해 메모리를 열기 때문에 키가 필요하지만, 모델을 호출하지는 않습니다. 이 파일을 내 프로젝트의 맨 위 폴더에 `agent_memory.py`와 나란히 복사하고, 그 프로젝트의 `.claude/settings.json`에 아래 내용을 넣습니다.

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

- **답변 전:** `UserPromptSubmit`이 질문으로 기억을 찾아 Claude에게 넘깁니다. 다른 작업이 많은 노트북에서 5~6초 걸렸습니다. 훅이 매번 새 프로세스로 시작해 로컬 모델을 불러오기 때문입니다. Claude는 그동안 기다립니다. `timeout`이 지나면 Claude Code는 기억 없이 진행합니다.
- **답변 후:** `Stop`은 별도의 프로세스를 띄우고 0.1초 안에 끝납니다. 대화는 9초쯤 뒤에 저장됐습니다. 그 전에 한 질문은 아직 그 대화를 찾지 못합니다.
- **실패하면:** Claude는 기억 없이 계속 진행하고, 까닭은 `.claude/memory/errors.log`에 남습니다.
- 입력한 글과 Claude의 마지막 답변이 모두 `.claude/memory`에 암호화 없이 저장됩니다. 이 폴더를 `.gitignore`에 넣고, 비밀번호나 키를 입력하는 곳에서는 이 훅을 쓰지 마세요.
- macOS나 Linux가 필요합니다. 입력한 글과 Claude의 마지막 답변은 `agent_memory.py`에서 고른 모델로도 전송됩니다. 이 예제에서는 OpenAI API입니다.
- MCP 서버는 없습니다.

## 파일에 저장하는 데모

```bash
uv run python -m amem.demo.conversation
```

API 키와 네트워크 없이 실행됩니다. 대화 세 마디를 SQLite 파일에 저장하면 두 번째 메모리 객체가 같은 파일을 열어 질문에 답합니다.

## 설정과 호출

- `add`는 모델을 최대 3번 호출합니다. 호출이 하나라도 실패하면 아무것도 저장하지 않습니다. 같은 `add`를 다시 호출하면 아직 받지 못한 답변만 요청합니다.
- `retrieval_k(model_name, category)`는 Table 8에 있는 k를 반환합니다.
- `MemorySettings(variant=...)`로 진화만 끄거나 연결과 진화를 모두 끌 수 있습니다. Table 3의 비교 실험과 같은 구성입니다.
- `amem.metrics`는 Appendix A.2의 지표를 제공합니다: F1, BLEU-1, ROUGE-L, ROUGE-2, METEOR, SBERT 유사도.
- `retrieval_k`는 `GPT-4o-mini`처럼 Table 8에 있는 모델 이름만 인식합니다. 그 밖의 이름에는 10을 반환하고 경고를 로그에 남깁니다.
- 도중에 다른 프로세스가 노트를 추가하면 `add`는 바뀐 노트를 기준으로 다시 시작합니다. 이때 여전히 유효한 답변은 다시 요청하지 않습니다.
- 같은 저장소를 실행할 때마다 다른 설정으로 열 수 있습니다. 설정은 새 노트를 만드는 방식에만 적용됩니다. 기존 노트를 읽는 방식은 바뀌지 않습니다.
- 논문에는 잊는 기능이 없습니다. 잘못된 노트는 `delete(note_id)`로 지울 수 있고, 그 노트로 향하는 연결도 함께 지워집니다. 그 노트 때문에 이미 수정된 다른 노트는 되돌리지 않습니다.
- 논문의 인코더는 긴 글을 잘라 냅니다. 대화가 길면 키워드와 맥락이 벡터에 반영되지 않을 수 있습니다.

## 저자 코드 따르기 <a id="authors-code"></a>

이 패키지는 기본적으로 논문을 따릅니다. 저자 코드의 방식은 인자 하나로 선택할 수 있습니다. 관련 코드는 `amem.memory.official`에 모아 두었습니다.

```python
from amem import open_memory

# The model and the encoder of the example above.
capped_memory = open_memory(ScriptedModel(write_reply), WordHashEncoder(), fidelity="official_links")
```

| `fidelity` | 달라지는 점 |
|---|---|
| `"paper"` (기본값) | 없습니다. `AgenticMemory(...)`와 똑같이 작동합니다. |
| `"official_links"` | 답변할 때 함께 가져오는 연결된 노트만 달라집니다. 검색된 노트 하나하나의 바로 뒤에 그 노트가 가리키는 노트를 붙입니다. 연결된 노트가 약 k개가 되면 멈추고, 그 뒤로는 검색된 노트마다 하나씩만 붙입니다. 우리 측정에서는 문항당 연결된 노트가 204개에서 85개로 줄었습니다. |
| `"official"` | 아래 항목이 모두 달라집니다. |

`"official"`에서 달라지는 점:

- 저자 코드의 프롬프트를 써서 연결과 진화를 한 번에 요청합니다. 첫 노트를 추가할 때도 요청합니다.
- 새 노트와 비교하는 노트가 10개에서 5개로 줄어듭니다. 비교할 노트는 원문만으로 검색합니다.
- 노트를 분석할 때 시간을 전달하지 않습니다. 임베딩하는 글에는 항목 이름이 붙고, 항목 순서도 다릅니다.
- 연결을 새 노트에만 저장합니다. 키워드는 수정하지 않습니다. 모델이 빈 태그 목록을 반환하면 태그를 지웁니다.
- 임베딩을 즉시 갱신하지 않고, 진화 100번마다 한꺼번에 갱신합니다.
- 질문을 받으면 모델이 먼저 키워드를 만들고, 그 키워드로 검색합니다.

`diff/cases`의 비교 입력에서는 `"official"`의 노트 생성과 검색 결과가 저자 코드와 같습니다. 유사도가 같은 노트끼리는 순서가 다를 수 있습니다.

다만 저자 코드를 그대로 옮긴 것은 아닙니다. `answer`는 이 패키지의 프롬프트를 씁니다. 존재하지 않는 노트 번호로 만든 연결은 버립니다. 저자 코드는 이 번호를 남겨 두기 때문에 나중에 생긴 노트로 연결되거나, 검색이 오류로 중단될 수 있습니다.

저자 코드 방식의 ROUGE-2는 `amem.metrics.official_scores.official_rouge_2`로 계산합니다.

## 그 밖의 작은 선택 <a id="smaller-choices"></a>

논문이 명확하지 않은 부분에서 고른 것 가운데 README에 없는 것입니다.

- 논문의 연결 프롬프트에는 답변 형식이 나와 있지 않아 연결할 노트의 id를 요청하는 한 줄을 프롬프트 끝에 추가했습니다.
- §3.3에는 키워드도 바뀐다고 나오지만, 논문의 답변 형식에는 키워드 필드가 없습니다. 그래서 프롬프트 끝에 지시를 추가해 키워드 필드, 이웃마다 하나씩의 항목, 동작 목록의 `update_neighbor`를 요청합니다.
- `tags_to_update`는 새 노트의 태그로 해석했습니다. 이웃의 태그를 담는 목록은 따로 있기 때문입니다.
- 논문에서는 프롬프트를 시스템 프롬프트라고 부르지만 여기서는 사용자 메시지 하나로 보냅니다. 사용자 메시지는 모든 채팅 서비스가 지원합니다.
- `merge`와 `prune` 동작은 프롬프트에 이름만 나오고 설명이 없습니다. 모델이 이 동작을 골라도 아무것도 바꾸지 않습니다.
- 키워드, 태그, 맥락 가운데 하나라도 비어 있는 답변은 오류로 처리합니다. 빈 단어가 있거나, 프롬프트에 없는 동작을 쓰거나, 진화하겠다고 하면서 논문에 적힌 항목을 하나라도 빠뜨려도 오류입니다. 동작 목록이 비어 있으면 아무것도 바꾸지 않습니다. 키워드와 태그가 프롬프트에서 요구한 3개보다 적으면 오류로 보지 않고 받아들입니다.
