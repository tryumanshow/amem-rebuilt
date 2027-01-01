# Measurements

What was measured with a real model, and under which conditions. The page for a first look is [README.md](README.md).

The questions come from three conversations of [LoCoMo](https://github.com/snap-research/locomo) (CC BY-NC 4.0): conv-26, conv-30 and
conv-49. The data is not part of this repository. The model is `gpt-4o-mini-2024-07-18` everywhere. It wrote the notes and answered.
OpenAI shuts this model down on January 14, 2027 ([schedule](https://developers.openai.com/api/docs/deprecations)). After that, nobody can measure with it again. We measured no other model.

F1 is the paper's: how far the words of the answer match the words of the expected answer, from 0 to 100. 389 of the 500 questions
have an answer in the conversation. For the other 111 the right reply is that there is none, so the main numbers leave them out.
The scores count each different word once, as the authors' evaluation does. `f1_score` in this package also counts repeated words. On the
389 questions it gives 0.1 to 0.8 points more, and the rows of each table keep their order.

Intervals are 95%, paired by question. They cover only the variation between questions, not that from building the memory again or
from asking on another day.

## Against the whole conversation and the authors' code

One run on 2026-12-28, with k from Table 8 of the paper. The rules were written before the first call of this comparison. For conv-30,
the answers of the whole conversation and of the authors' code came from a smaller run a few hours earlier.

| | F1, 389 questions | Input tokens per question, mean of 500 | conv-26 | conv-30 | conv-49 |
|---|---|---|---|---|---|
| Whole conversation in the prompt | 32.9 | 16,145 | 16,332 | 12,445 | 17,938 |
| This memory | 40.3 | 28,181 | 29,208 | 25,482 | 28,584 |
| The authors' code | 35.5 | 11,582 | 11,925 | 11,899 | 11,064 |
| The authors' code, k = 10 | 30.6 | 2,747 | 2,842 | 2,822 | 2,610 |

The tokens are those of the call that answers. The authors' code makes one more call, of about 114 tokens, to get search words.

| Difference | F1 (95% interval) |
|---|---|
| This memory less the whole conversation | +7.3 (+4.6 to +10.0) |
| This memory less the authors' code | +4.8 (+1.8 to +7.7) |
| The authors' code, k = 10 less k from Table 8 | -4.9 (-7.4 to -2.4) |

- On all 500 questions this memory scores 39.1.
- All rows use the answering prompt from the authors' code. `answer` uses our own prompt, and we did not measure its accuracy.
- The input is large because every note linked to a retrieved note is included. That adds about 204 linked notes per question to the
  40 to 50 most similar ones.

- The authors' code is their commit [c3bb1ee](https://github.com/WujiangXu/A-mem/commit/c3bb1ee6d4825b13460dd26be1444b5f870ddb64) of October
  2025. Their commit [b31a1dd](https://github.com/WujiangXu/A-mem/commit/b31a1ddd) of October 2026 corrects the grading and several faults of
  the memory. We looked for those faults in our records: none of the 1,345 suggested links led to a note that the model had not been shown,
  no reply was empty or cut off, and 1 of the 1,297 notes lost its tags. We had graded in the corrected way from the start.

## Beside the paper's numbers

The paper's values are from version 11 on arXiv (8 October 2025), the latest version on 2026-12-30. Version 10 has the same scores, tokens
and k, but other column names: the 27.02 under Multi hop below stands under Single hop there.

The paper's Table 1 has the same model, GPT-4o-mini. We did not measure its other models: GPT-4o, Qwen2.5 (1.5B and 3B), Llama 3.2
(1B and 3B), and in its appendix DeepSeek-R1-32B, Claude 3.0 Haiku and Claude 3.5 Haiku. A more or less capable model may give other
results.

| F1 | Single hop (187) | Multi hop (80) | Temporal (96) | Open domain (26) | No answer (111) | Tokens per question |
|---|---|---|---|---|---|---|
| Memory, in the paper | 44.65 | 27.02 | 45.85 | 12.14 | | 2,520 |
| This memory, 2026-12-28 | 44.7 | 26.6 | 47.9 | 21.9 | 35.2 | 28,181 |
| The authors' code, 2026-12-28 | 36.1 | 26.6 | 45.8 | 19.8 | 45.9 | 11,582 |
| The authors' code, k = 10, 2026-12-28 | 30.6 | 18.6 | 43.1 | 21.5 | 63.9 | 2,747 |
| This memory, `official_links`, k = 10, 2026-12-30 | 32.4 | 18.6 | 42.5 | 17.4 | 57.6 | 3,476 |
| Whole conversation, in the paper | 40.36 | 25.02 | 18.41 | 12.04 | | 16,910 |
| Whole conversation, 2026-12-28 | 38.1 | 22.4 | 35.3 | 19.1 | 28.0 | 16,145 |

The numbers in brackets are our questions. Weighted by the first four, the paper's memory scores 39.1 and its whole conversation 29.9.

**The paper's main claim did not show here.** The default reads 11.2 times the paper's tokens for a similar F1. With `official_links` and
k = 10 it reads 3,476 tokens, 1.4 times the paper's, and scores 31.0. The authors' code with k = 10 scores 30.6, so there is no clear
difference between the two: +0.5 (-2.4 to +3.3) on the 389 questions and -6.3 (-15.2 to +2.6) on the other 111, measured on different days.

The paper's score is closer to that of the authors' code with k from Table 8 (40 to 50), and its token count is closer to the one with k = 10.
We do not know why. We used 3 of the 10 conversations.

The paper's scores for the questions without an answer, 50.03 and 69.23, are not in this table. They were scored the opposite way, so they
cannot be compared with ours. The next section has both ways side by side.

The model has the same name, so a difference between models hardly explains the gap. These conditions differ or are
not known:

- We used 3 conversations. The paper reports one average for the dataset.
- We asked for `gpt-4o-mini-2024-07-18`. The paper names GPT-4o-mini without a version.
- We include every linked note. The paper does not say how many it includes, or how it counts the tokens.
- The answering prompt comes from the authors' code, because the paper prints none.

## Questions without an answer

For these 111 questions the answer is not in the conversation. The model is shown two choices: "Not mentioned in the conversation" and a
plausible false answer from the dataset. We count "not mentioned" as correct.

The evaluation behind the paper's numbers counted the false answer as correct. The authors say so in the `reference()` function of
[load_dataset.py](https://github.com/WujiangXu/A-mem/blob/f9a173dec325d84fcc97e7828775c7b241c33466/load_dataset.py#L27-L34), and their earlier
code scored that way. The question came up in issues [8](https://github.com/WujiangXu/A-mem/issues/8) and
[29](https://github.com/WujiangXu/A-mem/issues/29) of their repository.

These are the recorded answers of both days, scored in both ways. No question was asked again.

| | Said "not mentioned" | Gave the false answer | F1, "not mentioned" is correct | F1, the false answer is correct |
|---|---|---|---|---|
| Memory, in the paper | | | | 50.03 |
| Whole conversation, in the paper | | | | 69.23 |
| This memory, 2026-12-28 | 38 | 73 | 35.2 | 67.5 |
| The authors' code, 2026-12-28 | 51 | 60 | 45.9 | 58.2 |
| The authors' code, k = 10, 2026-12-28 | 71 | 39 | 63.9 | 38.8 |
| Whole conversation, 2026-12-28 | 30 | 81 | 28.0 | 74.6 |
| No limit (default), 2026-12-30 | 38 | 73 | 35.2 | 67.5 |
| `fidelity="official_links"`, 2026-12-30 | 45 | 65 | 41.4 | 61.3 |
| `fidelity="official_links"`, k = 10, 2026-12-30 | 64 | 45 | 57.6 | 44.6 |

- **In the last column, a higher score is not better.** It rises when the model gives more false answers. The default scores 17.5 points above
  the paper's memory there, which means that its answers match the false ones more often.
- Some replies said "not mentioned" and also gave the false answer. They count as "not mentioned": one each in the four rows of this memory,
  three for the authors' code and one for it with k = 10. One answer with the limit, two with the limit and k = 10, and one of the authors'
  code with k = 10 were neither of the two choices.
- F1 compares words, so an answer can score above 0 for sharing a word such as "in". That is why the F1 is not the share of correct answers.

Less the authors' code with k from Table 8, on these 111 questions, when "not mentioned" is correct:

| | F1 (95% interval) |
|---|---|
| This memory, 2026-12-28 | -10.6 (-19.4 to -1.8) |
| `fidelity="official_links"`, 2026-12-30 | -4.4 (-13.0 to +4.2) |
| `fidelity="official_links"`, k = 10, 2026-12-30 | +11.8 (+1.9 to +21.7) |
| The authors' code, k = 10, 2026-12-28 | +18.1 (+9.8 to +26.4) |

## With a limit on linked notes

The same questions, asked on 2026-12-30 from the notes stored for the run above. The plan was fixed before the first call: two
comparisons with the default, F1 on the 389 questions, and the input tokens that the API counts. For each question the three ways
were asked one after the other, in a random order. All 1,500 requests were answered.

| | F1, 389 questions | Less the default | F1, all 500 | Less the default | Notes per question | Input tokens per question |
|---|---|---|---|---|---|---|
| No limit (default) | 42.6 | | 41.0 | | 248 | 28,181 |
| `fidelity="official_links"` | 38.4 | -4.2 (-6.6 to -1.9) | 39.1 | -1.9 (-4.5 to +0.6) | 130 | 14,896 |
| `fidelity="official_links"`, k = 10 | 31.0 | -11.6 (-14.6 to -8.6) | 37.0 | -4.0 (-7.4 to -0.7) | 30 | 3,476 |

- **Both limits lower the score, so the default has none.** Two comparisons were made and the intervals were not widened for that.
- Fewer notes help on the 111 questions without an answer: 35.2 without a limit, 41.4 with it (+6.2, -1.7 to +14.1) and 57.6 with
  k = 10 (+22.4, +12.8 to +32.0).
- **With 10 notes the model often does not see the evidence.** LoCoMo marks the turns that hold the answer, and each turn is one note. We
  counted a question when all of its marked turns were among the notes that the answering call read, retrieved or linked. Two of the 389
  questions have no marked turn, so 387 are left. All the evidence was read for 350 of them by default, for 285 with the limit, and for 178
  with the limit and k = 10. Compared with the default, k = 10 scores 22.0 points lower (-27.4 to -16.6) on the 172 questions that lost
  evidence, and 2.9 lower (-6.3 to +0.5) on the 178 that kept it.
- **The default scored 2.4 points higher than on the first day** (+0.5 to +4.3), from the same notes in the same order. The first
  numbers stay in the table above, because the whole conversation and the authors' code were measured then.

Against the rows of the first day. The days differ, so read these as less exact:

| Less, on the 389 questions | Whole conversation | The authors' code |
|---|---|---|
| No limit (default) | +9.7 (+6.8 to +12.6) | +7.2 (+4.2 to +10.2) |
| `official_links` | +5.5 (+2.9 to +8.1) | +2.9 (-0.1 to +5.9) |
| `official_links`, k = 10 | -1.9 (-5.2 to +1.4) | -4.4 (-7.7 to -1.2) |

Input tokens per question with `official_links`: 15,136 in conv-26, 14,952 in conv-30 and 14,623 in conv-49. That is less than the
whole conversation in conv-26 and conv-49, and more in conv-30.

By conversation, the difference to the default:

| | conv-26 (152) | conv-30 (81) | conv-49 (156) |
|---|---|---|---|
| `official_links` | -5.1 (-8.7 to -1.4) | -3.4 (-7.0 to +0.3) | -3.8 (-8.2 to +0.5) |
| `official_links`, k = 10 | -13.5 (-18.3 to -8.8) | -6.6 (-12.1 to -1.2) | -12.3 (-17.4 to -7.1) |

By type of question, the difference to the default:

| | Single hop (187) | Multi hop (80) | Temporal (96) | Open domain (26) |
|---|---|---|---|---|
| `official_links` | -7.5 (-11.1 to -3.8) | -3.7 (-8.9 to +1.5) | -0.4 (-5.1 to +4.2) | +3.4 (-0.8 to +7.6) |
| `official_links`, k = 10 | -15.8 (-20.5 to -11.1) | -10.5 (-16.2 to -4.8) | -7.0 (-13.1 to -0.9) | -1.6 (-7.1 to +4.0) |

## What is not known

- What the rest of the lead comes from. Reading more linked notes explains part of it: with the limit, the lead over the authors' code
  is no longer certain. We did not separate the effect of the notes themselves.
- Whether the results hold for other conversations or models. Three conversations and one model were used, and the memory was built once.

## Compared with the authors' code on small inputs

We implemented the method from the paper before reading the authors' code. On the first comparison, 41 of 97 small inputs gave the same
output in both. A model of another family classified the other 56. In 47 the paper leaves the behavior open, in 8 the authors' code
differs from the paper, and 1 was counted against this code. We dispute that one, because the comparison script had miscounted.
[REPLICATION.md](REPLICATION.md#compared-with-the-authors-code) has the table.

## A check that the calls work

On 2026-12-30, after the last change of the code, we wrote five short turns and asked five easy questions about them, once with
`gpt-4o-mini` through the OpenAI API and once with `claude-haiku-5-5` through the Claude API. The memory led to the right answer all
ten times. This shows that the calls work, not how well the memory scores.
