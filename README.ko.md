# amem
<!-- generated:begin -->
[English](README.md) | 한국어

![논문 제목 카드](assets/card.png)

논문 "A-MEM: Agentic Memory for LLM Agents" ([arXiv 2502.12110](https://arxiv.org/abs/2502.12110))의 비공식 재구현입니다. [tryumanshow](https://github.com/tryumanshow)가 만들었습니다.

언어 모델 에이전트에 붙여 쓰는 메모리입니다. 대화가 들어올 때마다 노트를 하나 만들고 관련 있는 노트와 연결합니다. 새 노트로 기존 노트의 의미가 달라지면 기존 노트도 고칩니다.

## 결과

**논문의 주된 주장은 적은 토큰만 읽고도 정확하게 답한다는 것입니다. 우리 측정에서는 그런 결과가 나오지 않았습니다.** 답이 있는 문항에서 기본 설정은 논문과 점수가 비슷하지만 토큰을 11배 읽습니다. 읽는 양을 논문과 비슷하게 줄이면 점수가 31.0점으로, 논문의 39.1점보다 낮습니다. 저자 코드도 노트를 10개만 검색하면 30.6점입니다.

| 다른 방법과 비교 | F1, 답이 있는 389문항 | F1, 답이 없는 111문항 | 문항당 입력 토큰 |
|---|---|---|---|
| 논문에 실린 값: 메모리 | 39.1 |  | 2,520 |
| 논문에 실린 값: 메모리 없이 대화 전체를 프롬프트에 입력 | 29.9 |  | 16,910 |
| **이 메모리, 기본 설정** | 40.3 | 35.2 | 28,181 |
| 직접 측정한 값: 메모리 없이 대화 전체를 프롬프트에 입력 | 32.9 | 28.0 | 16,145 |
| 저자 코드 | 35.5 | 45.9 | 11,582 |
| 저자 코드, 검색 노트 10개 | 30.6 | 63.9 | 2,747 |

- **답이 있는 문항에서는 이 표에서 직접 측정한 넷 중 기본 설정의 점수가 가장 높습니다.** 대화 전체를 넣었을 때보다 7.3점(95% 구간 +4.6 ~ +10.0), 저자 코드보다 4.8점(+1.8 ~ +7.7) 높습니다. 대신 읽는 토큰도 가장 많습니다. 답이 없는 문항에서는 저자 코드가 45.9로 기본 설정의 35.2보다 높습니다. 이 문항에서 논문의 두 칸을 비운 이유는 채점 기준이 반대라 비교할 수 없기 때문입니다. 논문의 평가는 틀린 답을 정답으로 쳤고, 우리는 '대화에 없음'을 정답으로 쳤습니다([두 기준으로 채점한 점수](MEASUREMENTS.md#questions-without-an-answer)).

| 읽는 양을 줄이면 | F1, 답이 있는 389문항 | F1, 답이 없는 111문항 | 문항당 입력 토큰 |
|---|---|---|---|
| **이 메모리, 기본 설정** | 42.6 | 35.2 | 28,181 |
| 저자 코드처럼 연결된 노트 수 제한 ([설정](USING.ko.md#authors-code)) | 38.4 | 41.4 | 14,896 |
| 같은 제한에 검색 노트도 10개로 축소 | 31.0 | 57.6 | 3,476 |

이 표는 첫 번째 표와 다른 날 같은 메모리에 같은 질문을 다시 해서 얻은 결과라, 기본 설정의 점수가 첫 번째 표보다 2.4점 높습니다.
- **기본 설정은 연결된 노트를 모두 가져오기 때문에 토큰을 많이 읽습니다.** 질문과 비슷한 노트 40~50개에 연결된 노트 약 204개가 추가됩니다. 논문에는 연결된 노트 수의 상한이 없습니다. 저자 코드에는 상한이 있으며, 이를 적용하면 약 85개로 줄어듭니다. **이 상한을 적용하면 점수가 4.2점 떨어집니다**(-6.6 ~ -1.9). 검색하는 노트까지 10개로 줄이면 11.6점 떨어집니다(-14.6 ~ -8.6). 노트가 10개면 답의 근거를 모두 읽은 문항이 387개 중 350개에서 178개로 줄고, [근거를 놓친 172문항의 점수는 22.0점 떨어집니다](MEASUREMENTS.md#with-a-limit-on-linked-notes). 기본 설정의 높은 점수 중 일부는 많이 읽어서 얻은 것입니다.
- **많이 읽을수록 답이 없는 문항임을 알아채지 못하는 경우가 늘어납니다.** 이 문항에서 모델은 '대화에 없음'과 그럴듯하지만 틀린 답 중 하나를 고릅니다. 기본 설정은 111문항 중 73개에서 틀린 답을 골랐고, 38개만 '대화에 없음'이라고 맞혔습니다. 노트를 10개만 검색하면 맞힌 문항이 64개로 늘어납니다. 저자 코드보다 낮은 차이는 저자 코드의 상한을 적용하면 확실하지 않을 만큼 줄어듭니다(다른 날 측정).
- 다른 날 측정한 첫 번째 표와 비교하면, 상한을 적용해도 대화 전체를 넣었을 때보다 5.5점(+2.9 ~ +8.1) 높고, 읽는 토큰은 평균 8% 적습니다. 저자 코드보다는 2.9점 높지만 구간에 0이 포함되어(-0.1 ~ +5.9) 확실한 차이가 아닙니다. 기본 설정의 점수만 봐도 두 날 사이에 2.4점 차이가 났습니다.

- **모델:** 우리는 `gpt-4o-mini`, 논문은 GPT-4o-mini, GPT-4o, Qwen2.5, Llama 3.2를 썼습니다. 표에 실은 논문 값도 GPT-4o-mini로 측정한 것이라, 논문과의 차이를 모델 차이로 설명하기는 어렵습니다. 다만 논문은 모델의 세부 버전을 밝히지 않았습니다. **OpenAI는 2027년 1월 14일에 `gpt-4o-mini`를 종료합니다([일정](https://developers.openai.com/api/docs/deprecations)). 그 뒤에는 같은 모델로 이 점수를 다시 잴 수 없습니다.** 아래 예제는 `gpt-6-luna`를 씁니다. 이 모델로는 점수를 재지 않았고, 결과가 다를 수 있습니다. 논문에 나온 다른 모델은 측정하지 않았습니다. 채점에는 모델을 쓰지 않습니다. 모델의 능력에 따라 결과가 달라질 수 있습니다.
- **조건:** 긴 대화에 대해 질문하는 벤치마크 LoCoMo에서 대화 3개만 사용했습니다. 답변 프롬프트는 논문에 없어서 저자 코드의 프롬프트를 썼습니다. 논문의 점수는 저자 코드가 노트를 40~50개 검색할 때와, 토큰 수는 10개 검색할 때와 더 가깝습니다. 까닭은 모릅니다. 메모리는 한 번만 만들었고, 질문은 표마다 다른 날에 한 번씩 두 번 실행했습니다.
- **논문의 조건:** GPT-4o-mini, LoCoMo 전체, arXiv v11의 값.
- **점수:** F1(0~100)이며, 답변과 정답의 단어가 얼마나 겹치는지를 나타냅니다. 논문에는 질문 종류별 F1만 나와 있습니다. 그래서 첫 번째 표에는 논문의 종류별 점수를 이번 평가의 종류별 문항 수로 가중 평균해 실었습니다. 점수 차이는 반올림하기 전 값으로 계산했기 때문에, 표의 숫자를 뺀 값과 0.1 다를 수 있습니다.

모든 조건과 자세한 결과는 [MEASUREMENTS.md](MEASUREMENTS.md)(영어)에 있습니다.

## 실행 방법

Python과 [uv](https://docs.astral.sh/uv/)가 필요합니다.

```bash
git clone https://github.com/tryumanshow/amem-rebuilt
cd amem-rebuilt
uv sync
```

### API 키 없이

아래 코드를 레포 폴더에 `without_model.py` 파일로 저장합니다:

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

실행:

```bash
.venv/bin/python without_model.py
```

출력:

```text
('2',)
photography
```

### 실제 모델로

준비물: `OPENAI_API_KEY`. Claude를 사용한다면 `ANTHROPIC_API_KEY`. 처음 실행하면 작은 로컬 모델을 내려받습니다. 이 예제에는 추가 설치가 필요합니다.

```bash
uv sync --extra encoder --extra openai --extra anthropic
```

아래 코드를 레포 폴더에 `with_model.py` 파일로 저장합니다:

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

실행:

```bash
.venv/bin/python with_model.py
```

출력:

```text
Taking photos
```

새로 받은 레포에서 실제 모델로 한 번 실행한 결과입니다 (OpenAI API의 `gpt-6-luna`, 2027-01-01). 모델의 답변은 실행할 때마다 다를 수 있습니다. Claude API의 `claude-haiku-5-5` 모델로도 한 번 실행했습니다. 그때 바꾼 줄: `from amem.providers.anthropic_model import AnthropicModel`, `memory = AgenticMemory(AnthropicModel("claude-haiku-5-5"), SentenceEncoder())` 테스트하지 않은 호출 방식: `codex exec` (`CodexModel`, 로그인한 `codex` 명령 필요), 로컬 모델과 그 밖의 모델 (`LiteLLMModel`, extra `litellm` 필요); `claude -p` (`ClaudeCodeModel`, 로그인한 `claude` 명령 필요). 이 예제는 마지막 수정 전에만 실행해 봤고, 수정한 뒤로는 실행하지 않았습니다.

`claude -p` 방식은 본인의 Claude 로그인을 사용하므로 개인 연구용입니다. 제품이나 서비스, 다른 사람의 요청을 처리할 때는 API 키가 필요합니다 ([약관](https://code.claude.com/docs/en/legal-and-compliance)). 다시 측정할 수 있는 것: 노트가 10,000개일 때의 추가 및 검색 속도. 명령과 비용은 [REPLICATION.md](REPLICATION.md#measure-again)(영어)에 있습니다.

## 내 코드에 넣기

레포를 받지 않아도 됩니다. 내 프로젝트에서 설치합니다:

```bash
uv add "amem[encoder,openai] @ git+https://github.com/tryumanshow/amem-rebuilt"
```

에이전트가 답변하기 전에 관련 기억을 검색하고, 답변한 뒤에 대화를 저장합니다. `OPENAI_API_KEY`가 필요합니다. 아래 코드를 내 프로젝트에 `my_agent.py` 파일로 저장합니다:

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

실행:

```bash
.venv/bin/python my_agent.py
```

출력:

```text
I have a border collie called Rex.
Notes:

What breed is my dog?
Notes:
- User: I have a border collie called Rex. Assistant: I see.
```

- **껐다 켜도 남게 하기:** `SqliteNoteStore`는 노트가 생길 때마다 파일에 저장합니다. 같은 파일을 다시 열면 저장한 노트를 그대로 쓸 수 있습니다. 파일 하나를 여러 프로세스가 함께 써도 됩니다.
- **내 모델 쓰기:** [모델 표](USING.ko.md#models)에 있는 다른 클래스로 바꾸거나, `complete(request)` 메서드를 구현한 객체를 직접 만들어 넘깁니다.
- **[`examples/agent_memory.py`](examples/agent_memory.py):** 어떤 에이전트에도 붙일 수 있는 함수 두 개입니다. 답변 전에 `recall`을, 답변 후에 `store`를 호출합니다. `store`는 모델을 최대 3번 호출하며, `gpt-6-luna`로 6번 재 보니 3~12초 걸렸습니다. 사용자가 응답을 기다리지 않는 곳에서 실행하세요.
- **[`examples/claude_code_hook.py`](examples/claude_code_hook.py):** Claude Code의 훅에서 이 두 함수를 호출합니다. 훅은 매번 새 프로세스로 시작해 로컬 모델을 다시 불러오므로, 질문마다 5~6초가 더 걸립니다. [설정 방법](USING.ko.md#agent). MCP 서버는 제공하지 않습니다.

자세한 내용은 [USING.ko.md](USING.ko.md)에 있습니다.

## 작동 방식

| 단계 | 코드가 하는 일 | 코드 | 테스트 |
|---|---|---|---|
| 노트 생성 (§3.1) | 모델이 키워드, 태그, 한 문장짜리 맥락을 만듭니다. 원문과 이 세 가지를 합쳐 임베딩합니다. | [`AgenticMemory._construct_note`](src/amem/memory/agentic_memory.py#L319-L333) | [note joins the interaction and the understanding of the model](tests/spec/test_agentic_memory.py#L285-L294) |
| 연결 생성 (§3.2) | 가장 비슷한 노트 10개를 모델에 보여 주면, 모델이 그중에서 연결할 노트를 고릅니다. | [`link_notes`](src/amem/memory/_note_changes.py#L19-L41) | [links follow the decision of the model](tests/spec/test_agentic_memory.py#L39-L47) |
| 메모리 진화(memory evolution) (§3.3) | 모델을 한 번 더 호출합니다. 이때 모델은 연결을 추가하거나, 새 노트의 태그를 바꾸거나, 이웃 노트의 맥락과 태그와 키워드를 고칩니다. 고친 노트는 임베딩을 다시 계산합니다. | [`evolve_notes`](src/amem/memory/_note_changes.py#L44-L72) | [stored notes change only when the model decides](tests/spec/test_agentic_memory.py#L50-L65) |
| 검색 (§3.4) | 가장 비슷한 노트 k개를 찾고, 그 노트에 연결된 노트까지 함께 가져옵니다. | [`AgenticMemory.retrieve`](src/amem/memory/agentic_memory.py#L216-L236) | [linked notes follow the most similar ones](tests/spec/test_agentic_memory_p4.py#L238-L261) |

## 아키텍처

- **모듈러 모놀리스(modular monolith):** 내 프로세스 안에서 도는 라이브러리 하나이고, 단위마다 폴더가 따로 있습니다 ([`AgenticMemory`](src/amem/memory/agentic_memory.py#L101-L435)).
- **포트와 어댑터(ports and adapters):** 기억을 다루는 코드는 모델, 인코더, 저장소의 규격만 알고, 실제 연결은 제공자별 클래스가 맡습니다 ([`LanguageModel`](src/amem/language/contracts.py#L80-L92), [`OpenAIModel`](src/amem/providers/openai_model.py#L30-L64)).
- **import 방향**은 왼쪽에서 오른쪽뿐이고 테스트로 확인합니다: `demo` → `providers`, `metrics`, `memory` → `settings`, `language`, `stores` → `notes`. 저장소의 규격은 저장소 구현과 같은 폴더에 있습니다. `AgenticMemory`는 사용량 집계와 로그까지 맡고 있고, 이를 분리하라는 리뷰 지적이 남아 있습니다. 아래 이유는 설계를 확정한 뒤에 적었습니다.

| 선택 | 이유 | 고르지 않은 방법 | 대가 | 누구의 이유 |
|---|---|---|---|---|
| 노트를 SQLite 파일 하나에, 또는 프로세스 안에만 둡니다. | 따로 띄울 서버가 없습니다. 새 노트와 그 때문에 바뀐 노트는 함께 저장되거나 아예 저장되지 않습니다. | 서비스로 따로 띄우는 벡터 데이터베이스. | 검색할 때마다 모든 노트와 비교하므로 노트가 늘수록 느려집니다. | 우리 |
| 저장할 때마다 개정 번호를 확인하고, 다른 쪽이 먼저 저장했으면 `add`를 다시 시작합니다. | 새 노트가 옛 노트를 바꿀 수 있어서, 동시에 저장하면 서로의 변경을 덮어쓸 수 있습니다. | 모델이 답하는 동안 파일을 잠그는 방법. | 충돌이 나면 `add`가 모델을 다시 호출할 수 있습니다. | 우리 |
| 저자 코드가 다르게 하는 부분은 `official.py` 한 모듈에 모았습니다. | 기본 동작은 논문을 따르면서, 저자 방식으로도 실행할 수 있습니다. | 단계마다 스위치를 넣는 방법. | 일부 단계는 두 벌이라 둘 다 관리해야 합니다. | 우리 |

## 논문이 명확하지 않은 부분과 우리의 선택

| 논문 | 우리의 선택 | 이유 |
|---|---|---|
| Eq. 7은 이웃마다 모델을 한 번씩 호출합니다. 그런데 답변 형식은 모든 이웃을 목록 하나에 담습니다. | 모델을 한 번만 호출하고, 목록의 순서로 어느 이웃인지 구분합니다. | 논문에 실린 프롬프트가 더 구체적입니다. |
| 답변의 항목 수가 이웃 수보다 적을 때의 처리 방법이 논문에 없습니다. | 가장 가까운 이웃부터 차례로 적용합니다. 그래서 엉뚱한 노트를 수정할 수 있습니다. `MemorySettings(neighbor_updates="complete_only")`로 설정하면 이런 경우에 이웃을 수정하지 않습니다. | 답변만 봐서는 각 항목이 어느 이웃에 해당하는지 알 수 없습니다. `gpt-4o-mini`에서는 `add` 10번 중 약 9번이 이런 경우였습니다. 점수에 미치는 영향은 측정하지 않았습니다. |
| 연결 정보를 두 노트에 모두 저장하는지 논문에 없습니다. | 양쪽 노트에 모두 저장합니다. 한쪽이 검색되면 다른 쪽도 함께 가져옵니다. | 논문은 관련 기억이 서로 연결된다고 설명합니다. |
| 질문에 답할 때 쓰는 프롬프트가 논문에 없습니다. | 프롬프트를 직접 작성했습니다. 다만 위의 결과는 저자 코드의 프롬프트로 측정했습니다. | 논문에는 프롬프트에 들어가는 노트의 형식만 나와 있습니다. 직접 작성한 프롬프트의 점수는 측정하지 않았습니다. |

## 한계와 남은 결함

- 해결하지 못한 결함: 3건 (low 3). 원인별로 센 수이고, 모두 실패하는 테스트로 확인했습니다.
  - (low) 논문은 키워드 3개 이상, 태그 3개 이상을 요구합니다. 이 코드는 1개나 2개만 있는 답변도 통과시킵니다. **이렇게 둔 까닭:** `add`는 모델에 재요청하지 않습니다. 답변을 거부하면 그 대화는 저장되지 않습니다. **쓸 때의 영향:** 이런 노트는 검색에 걸릴 단어가 적습니다. 측정에 쓴 메모리에서는 노트 1,297개 중 65개가 키워드나 태그가 3개 미만이었습니다.
  - (low) 논문이 정한 진화 답변 형식에는 항목이 여섯 가지 있습니다. 이 코드는 진화하지 않겠다는 답변이면 나머지 항목이 빠져 있어도 받아들입니다. **이렇게 둔 까닭:** 진화하지 않으면 바뀌는 노트가 없으므로 빠진 항목을 쓸 일이 없습니다. 진화하겠다는 답변에는 여섯 가지가 모두 있어야 합니다. **쓸 때의 영향:** 알려진 영향은 없습니다. 새 노트는 저장되고 다른 노트는 바뀌지 않습니다.
  - (low) 모델이 연결할 노트를 고를 때 새 노트의 태그를 받지 못합니다. 논문은 속성이 같은 노트끼리 연결한다고 설명합니다. **이렇게 둔 까닭:** 논문에 실린 프롬프트에는 새 노트의 태그 항목이 없습니다. 태그를 추가하면 점수를 측정할 때 쓴 프롬프트와도 달라집니다. **쓸 때의 영향:** 태그로만 알 수 있는 관련성은 놓칠 수 있습니다. 원문, 키워드, 맥락은 모델에 전달합니다.
- 마지막으로 코드를 바꾼 뒤에는 위의 예제로 실제 모델을 확인했고 (OpenAI API의 `gpt-6-luna`, Claude API의 `claude-haiku-5-5`), 모든 기능을 확인하지는 않았습니다.
- 논문에 실린 결과 96개는 같은 조건으로 측정하지 못했습니다.
- 이 레포의 명령으로는 F1 결과를 다시 측정할 수 없습니다. 질문을 실행한 프로그램이 레포에 없습니다.
- 연결된 노트는 논문과 마찬가지로 `k`에 포함하지 않습니다. 그래서 위의 결과처럼 대화 전체를 넣었을 때보다 문항당 토큰이 많아질 수 있습니다.
- 노트가 늘어날수록 검색이 느려집니다. 질문을 모든 노트와 비교하기 때문입니다. 새 노트도 기존 노트들과 비교해야 하므로, 메모리 하나에는 한 번에 노트 하나만 추가할 수 있습니다.
- 노트를 저장한 직후에 프로세스가 종료되면, 호출한 쪽은 저장됐는지 알 수 없습니다. 이때 같은 노트를 다시 추가하면 중복 저장됩니다.
- 저장한 글은 선택한 언어 모델로 전송됩니다. 저장한 글에는 모델의 동작을 유도하려는 내용이 있을 수 있습니다. 이 점은 다른 프롬프트와 같습니다.

논문의 모든 문장을 어떻게 검증했는지, 전체 수치와 남은 지적은 [REPLICATION.md](REPLICATION.md)(영어)에 있습니다. 라이선스는 [MIT](LICENSE)이고, 다른 곳에서 가져온 것은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)(영어)에 있습니다.

<!-- generated:end -->
