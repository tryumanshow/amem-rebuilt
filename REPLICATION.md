<!-- generated:begin -->
# Replication record

Back to the [README](README.md).

## The paper's main claim

“A-M EM demonstrates significant computational and cost efficiency alongside strong performance.”

## The paper's words behind each step

| Step | The paper |
|---|---|
| Note construction (§3.1) | “enables autonomous generation of contextual descriptions” |
| Link generation (§3.2) | “Link generation automatically establishes connections between memories by identifying shared attributes and similar contextual descriptions.” |
| Memory evolution (§3.3) | “Memory evolution enables existing memories to dynamically adapt as new experiences are analyzed, leading to the emergence of higher-order patterns and attributes.” |
| Retrieval (§3.4) | “When related memory is retrieved, similar memories that are linked within the same box are also automatically accessed.” |

## Compared with the authors' code

This code was written from the paper alone and frozen before the authors' code was opened. Then the same 97 small cases went through both. A judge of another model family sorted the differences.

| | Same output | Different |
|---|---|---|
| Before any fixes | 41 of 97 | 56: the paper does not say 47, ours is against the paper 1, theirs is against the paper 8 |
| After fixes made with their code open | 41 of 97 | 56, each with a recorded reason |
| Cases added after that | 15 of 18 | 3 |

Only the first row shows how much we got right from the paper alone.

**Not all inputs are in this repository.** We compared on 115 inputs. `diff/cases` holds 110 of them. 5 are left out only because they contain text of LoCoMo, whose license (CC BY-NC 4.0) does not allow it here: `embedded-text-of-the-paper`, `embedded-text`, `note-analysis-odd-characters`, `note-analysis-time-in-prompt`, `note-analysis`. We still ran them, but you cannot repeat those 5 from this repository.

## Measure again

| What | Command | Cost | Run from a fresh clone |
|---|---|---|---|
| Speed of adding and searching notes, with 10,000 notes | `.venv/bin/python tools/prod/bench.py` | none | yes |

## Where our numbers are far from the paper's or the authors' code's

- **Compared with other methods / This memory, default / F1, 111 questions without one, beside Paper: its memory:** not given in the paper, 35.2464 here
- **When it reads less / This memory, default / F1, 111 questions without one, beside Paper: its memory:** not given in the paper, 35.2464 here
- **When it reads less / With the authors' limit on linked notes (how) / F1, 111 questions without one, beside Paper: its memory:** not given in the paper, 41.4401 here
- **When it reads less / With that limit and 10 retrieved notes / F1, 111 questions without one, beside Paper: its memory:** not given in the paper, 57.649 here
- **Compared with other methods / Our run: no memory, whole conversation in the prompt / F1, 111 questions without one, beside Paper: no memory, whole conversation in the prompt:** not given in the paper, 28.0054 here

The two values do not measure the same thing. The paper has scores for these questions, 50.03 with its memory and 69.23 with the whole conversation, but they were graded the opposite way.

- Checked grading: For questions without an answer, the evaluation behind the paper's numbers counted the plausible false answer as correct. We count "not mentioned" as correct.

- **Compared with other methods / This memory, default / Input tokens per question, beside Paper: its memory:** 2,520 in the paper, 28,180.7 here
- **When it reads less / This memory, default / Input tokens per question, beside Paper: its memory:** 2,520 in the paper, 28,180.7 here
- **When it reads less / With the authors' limit on linked notes (how) / Input tokens per question, beside Paper: its memory:** 2,520 in the paper, 14,896.2 here

Cause not known. The default reads every linked note. The paper gives no limit on them and does not say how it counts tokens, so the cause of its low count is not known.

- Checked grading: Our tokens are those that the API counts for the call that answers. The paper reports the average token length for answering one question.
- Checked data and averaging: We asked 500 questions about 3 of the 10 conversations. The paper reports one average for each question type; we weighted those by the number of our questions.
- Checked prompts and settings: k is from Table 8 of the paper. The paper prints no answering prompt, so the one from the authors' code was used. It says that linked notes are read too, and gives no limit.
- Checked newer versions of the paper, the authors' issues and latest code: Version 11 is the latest on arXiv. Its GPT-4o-mini scores, tokens and k are those of version 10. None of the issues we read in the authors' repository explains the difference.
- Checked a sample of wrong answers: In 15 sampled answers of the default that scored under 20, most name another fact. Two give a relative date such as "next month" where a date was expected.
- Checked the authors' code under the same conditions: On the same questions the authors' code reads 11,582 tokens with k from Table 8 and 2,747 with 10 notes. The paper's count is closer to the second.
- Checked our own code: The default adds every linked note, about 204 per question, as the paper describes. The authors' code stops after a limit.

- **When it reads less / This memory, default / F1, 389 questions with an answer, beside Paper: its memory:** 39.1475 in the paper, 42.6373 here

Cause not known. The score is higher than the paper's on this day and about the same on the first day. The cause is not known.

- Checked grading: The scores use the authors' F1, which counts each word once. The package's own f1_score also counts repeated words. It gives 0.1 to 0.8 points more on the 389 questions and keeps the order of the rows.
- Checked data and averaging: We asked 500 questions about 3 of the 10 conversations. The paper reports one average for each question type; we weighted those by the number of our questions.
- Checked prompts and settings: k is from Table 8 of the paper. The paper prints no answering prompt, so the one from the authors' code was used. It says that linked notes are read too, and gives no limit.
- Checked newer versions of the paper, the authors' issues and latest code: Version 11 is the latest on arXiv. Its GPT-4o-mini scores, tokens and k are those of version 10. None of the issues we read in the authors' repository explains the difference.
- Checked a sample of wrong answers: In 15 sampled answers of the default that scored under 20, most name another fact. Two give a relative date such as "next month" where a date was expected.
- Checked the authors' code under the same conditions: On the same questions the authors' code scores 35.5 with k from Table 8 and 30.6 with 10 notes. The paper's score is closer to the first.
- Checked our own code: The same memory scored 40.3 two days earlier. The two days differ by 2.4 points. No departure from the paper was found that would raise the score.

- **When it reads less / With that limit and 10 retrieved notes / F1, 389 questions with an answer, beside Paper: its memory:** 39.1475 in the paper, 31.045 here

Cause not known. With the limit and 10 notes the tokens are close to the paper's and the score is lower. The authors' code does the same with 10 notes. The cause of the gap to the paper is not known.

- Checked grading: The scores use the authors' F1, which counts each word once. The package's own f1_score also counts repeated words. It gives 0.1 to 0.8 points more on the 389 questions and keeps the order of the rows.
- Checked data and averaging: We asked 500 questions about 3 of the 10 conversations. The paper reports one average for each question type; we weighted those by the number of our questions.
- Checked prompts and settings: k is from Table 8 of the paper. The paper prints no answering prompt, so the one from the authors' code was used. It says that linked notes are read too, and gives no limit.
- Checked newer versions of the paper, the authors' issues and latest code: Version 11 is the latest on arXiv. Its GPT-4o-mini scores, tokens and k are those of version 10. None of the issues we read in the authors' repository explains the difference.
- Checked a sample of wrong answers: 30 sampled answers that scored 0 with 10 notes were read. For 18 of them, none of the notes with the evidence had been read by the answering call.
- Checked the authors' code under the same conditions: On the same questions the authors' code scores 35.5 with k from Table 8 and 30.6 with 10 notes. The paper's score is closer to the first.
- Checked our own code: Every note with the evidence was read for 178 of 387 questions with 10 notes, and for 350 by default. Where notes were lost, the score fell by 22.0 points. With 10 notes each, this code scores 0.5 points above the authors' (-2.4 to +3.3), on different days.

- **Compared with other methods / Our run: no memory, whole conversation in the prompt / F1, 389 questions with an answer, beside Paper: no memory, whole conversation in the prompt:** 29.8954 in the paper, 32.9446 here

Cause not known. The whole conversation scores higher here than in the paper on questions about time (35.3 against 18.41) and lower on single hop and multi hop. The cause is not known.

- Checked grading: The scores use the authors' F1, which counts each word once. The package's own f1_score also counts repeated words. It gives 0.1 to 0.8 points more on the 389 questions and keeps the order of the rows.
- Checked data and averaging: We asked 500 questions about 3 of the 10 conversations. The paper reports one average for each question type; we weighted those by the number of our questions.
- Checked prompts and settings: k is from Table 8 of the paper. The paper prints no answering prompt, so the one from the authors' code was used. It says that linked notes are read too, and gives no limit.
- Checked newer versions of the paper, the authors' issues and latest code: Version 11 is the latest on arXiv. Its GPT-4o-mini scores, tokens and k are those of version 10. None of the issues we read in the authors' repository explains the difference.
- Checked a sample of wrong answers: In 15 sampled answers that scored under 20, most name another fact. Two give a relative date.
- Checked our own code: This row does not use the memory: the whole conversation goes into the prompt. No fault was found in how it is built.
- Not checked, the authors' code under the same conditions: The authors' code was run only with its memory, not with the whole conversation in the prompt.

- **Compared with other methods / This memory, default / F1, 389 questions with an answer, beside The authors' code:** 35.4778 with the authors' code, 40.2531 here
- **When it reads less / This memory, default / F1, 389 questions with an answer, beside The authors' code:** 35.4778 with the authors' code, 42.6373 here

The two values do not measure the same thing. The two rows do not read the same notes: the default has no limit on linked notes and the authors' code has one. The row with that limit is the one to compare.

- Checked grading: The scores use the authors' F1, which counts each word once. The package's own f1_score also counts repeated words. It gives 0.1 to 0.8 points more on the 389 questions and keeps the order of the rows.
- Checked data and averaging: Both rows are the same 500 questions about the same 3 conversations, answered with the same prompt.
- Checked prompts and settings: The default adds every linked note, and the authors' code stops after a limit. With that limit here, the differences are +2.9 (-0.1 to +5.9) on the 389 questions and -4.4 (-13.0 to +4.2) on the other 111, and the tokens are 14,896 against 11,582. The runs are from different days.

- **Compared with other methods / This memory, default / F1, 111 questions without one, beside The authors' code:** 45.8502 with the authors' code, 35.2464 here
- **When it reads less / This memory, default / F1, 111 questions without one, beside The authors' code:** 45.8502 with the authors' code, 35.2464 here

The two values do not measure the same thing. The two rows do not read the same notes: the default has no limit on linked notes and the authors' code has one. The row with that limit is the one to compare.

- Checked grading: Both rows count "not mentioned" as correct for these questions.
- Checked data and averaging: Both rows are the same 500 questions about the same 3 conversations, answered with the same prompt.
- Checked prompts and settings: The default adds every linked note, and the authors' code stops after a limit. With that limit here, the differences are +2.9 (-0.1 to +5.9) on the 389 questions and -4.4 (-13.0 to +4.2) on the other 111, and the tokens are 14,896 against 11,582. The runs are from different days.

- **Compared with other methods / This memory, default / Input tokens per question, beside The authors' code:** 11,582.1 with the authors' code, 28,180.7 here
- **When it reads less / This memory, default / Input tokens per question, beside The authors' code:** 11,582.1 with the authors' code, 28,180.7 here

The two values do not measure the same thing. The two rows do not read the same notes: the default has no limit on linked notes and the authors' code has one. The row with that limit is the one to compare.

- Checked grading: Both token counts are those of the API for the call that answers.
- Checked data and averaging: Both rows are the same 500 questions about the same 3 conversations, answered with the same prompt.
- Checked prompts and settings: The default adds every linked note, and the authors' code stops after a limit. With that limit here, the differences are +2.9 (-0.1 to +5.9) on the 389 questions and -4.4 (-13.0 to +4.2) on the other 111, and the tokens are 14,896 against 11,582. The runs are from different days.

## Deviations (tagged in code)

- **Eq. 7 “This evolution process can be formally expressed as: mj ← LLM(mn ∥Mnear …”** Decision: Ps3, the more specific source (the choice on Eq. 7 vs Ps3) | One call per new note decides on all neighbours together, as Ps3 lays it out, while Eq. 7 writes one call per neighbour. `[ours]`
- **Appendix B.3 “All the above information should be returned in a list format according …”** Decision: the JSON object: it is the more detailed and comes last; the list sentence stays in the prompt (the choice on Ps3 list sentence vs Ps3 JSON sentence) | The reply is read as the JSON object of the structure that follows, not as the list of this sentence; the sentence stays in the prompt. `[ours]`

## Out of scope

- **§4.1 Dataset and Evaluation “While previous datasets contain dialogues with around 1K tokens over 4-5 sessions, …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **§4.1 Dataset and Evaluation “The LoCoMo dataset comprises diverse question types designed to comprehensively evaluate different …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **§4.1 Dataset and Evaluation “In total, LoCoMo contains 7,512 question-answer pairs across these categories.”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **§4.1 Dataset and Evaluation “It is question-answering dataset derived from long-term multi-party dialogues.”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **§4.1 Dataset and Evaluation “The dataset is derived from popular TV shows (Friends, The Big Bang …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Method “Besides reporting experiment results with four additional metrics (ROUGE-L, ROUGE-2, METEOR, and …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **§4.5 Hyperparameter Analysis “The results reveal an interesting pattern: while increasing k generally leads to …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Figure 3 “This trend is particularly evident in Multi Hop and Open Domain 7 …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Figure 3 “7 F1 25.87 BLEU-1 27.5 47.5 27.02 26.97 45.0 19.91 19.45 20.19 …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Figure 3 “20 30 k values 40 10 50 44.55 F1 BLEU-1 35 40 …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Figure 3 “Figure 3: Impact of memory retrieval parameter k across different task categories …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.1 Detailed Baselines Introduction “21 13 APPENDIX A Experiment A.1 Detailed Baselines Introduction LoCoMo [22] takes …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.1 Detailed Baselines Introduction “LoCoMo [22] takes a direct approach by leveraging foundation models without memory …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.1 Detailed Baselines Introduction “For each query, it incorporates the complete preceding conversation and questions into …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.1 Detailed Baselines Introduction “ReadAgent [17] tackles long-context document processing through a sophisticated three-step methodology: it …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.1 Detailed Baselines Introduction “MemoryBank [39] introduces an innovative memory management system that maintains and efficiently …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.1 Detailed Baselines Introduction “MemGPT [25] presents a novel virtual context management system drawing inspiration from …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “In our analysis of non-GPT models, specifically Qwen2.5 and Llama 3.2, A-M …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “The Multi-Hop category showcases particularly striking results, where Qwen2.5-15b with A-M EM …”** Decision: the tables (the choice on §4.3 and Appendix A.3 vs Tables 1, 5, 6) | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “This pattern of superiority extends consistently across METEOR and SBERT”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 5 “This pattern of superiority extends consistently across METEOR and SBERT 15 Table …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 5 “Results are reported in ROUGE-2 and ROUGE-L scores, abbreviated to RGE-2 and …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 5 “RGE-L. The best performance is marked in bold, and our proposed method …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 5 “Method 1.5b 3b Llama 3.2 1b 3b Qwen2.5 4o GPT 4o-mini Model …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “While LoComo and MemGPT demonstrate strong capabilities in Open Domain and Adversarial …”** Decision: the tables (the choice on §4.3 and Appendix A.3 vs Tables 1, 5, 6) | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “Using GPT-4o-mini, A-M EM achieves a ROUGE-L score of 44.27 in Multi-Hop …”** Decision: the tables (the choice on §4.3 and Appendix A.3 vs Tables 1, 5, 6) | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “This significant advantage maintains consistency across other metrics, with METEOR scores of …”** Decision: the tables (the choice on §4.3 and Appendix A.3 vs Tables 1, 5, 6) | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Appendix A.3 Comparison Results “Besides, we also show the experimental results with different foundational models including …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 6 “16 Table 6: Experimental results on LoCoMo dataset of QA tasks across …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 6 “Results are reported in METEOR and SBERT Similarity scores, abbreviated to ME …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 6 “SBERT. The best performance is marked in bold, and our proposed method …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 6 “1.5b 3b Llama 3.2 1b 3b Qwen2.5 4o GPT 4o-mini Model Method …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 7 “Table 7: Experimental results on LoCoMo dataset of QA tasks across five …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 7 “Results are reported in F1 and BLEU-1 (%) scores with different foundation …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Table 7 “Method Multi Hop F1 BLEU-1 LOCOMO M EM GPT A-M EM 8.58 …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run
- **Limitations “Answer: [No] Justification: The experiments utilize the API of Large Language Models. …”** Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run

## Official-code variants (selectable)

Where the paper and the paper-era official code differ, the default follows the paper. The official code's behavior is kept as a live alternative, chosen by one repo-wide setting: `fidelity` = `official` (default `paper`). Both paths are tested.

- **§3.3 Memory Evolution “The link generation process first retrieves the most relevant historical memories and …”** whether link generation and memory evolution are two calls: official branch `src/amem/memory/official.py:207-239`; tests `tests/test_official_unit.py::test_official_links_and_evolution_are_one_call_and_the_first_note_is_asked_too`
- **§3.3 Memory Evolution “The concept of a ’box’ describes that related memories become interconnected through …”** which end of a link knows it: official branch `src/amem/memory/official.py:207-239`; tests `tests/test_official_unit.py::test_official_link_is_known_to_the_new_note_only_and_unknown_positions_are_dropped`
- **§3.3 Memory Evolution “When related memory is retrieved, similar memories that are linked within the …”** how many linked notes come along with the k most similar ones, and in which order: official branch `src/amem/memory/official.py:106-123`; tests `tests/test_official_unit.py::test_official_linked_notes_follow_their_note_and_stop_after_about_k`
- **Eq. 2 “The note construction process involves prompting the LLM with carefully designed templates …”** whether the time of an interaction goes into the analysis prompt: official branch `src/amem/memory/official.py:182-198`; tests `tests/test_official_unit.py::test_official_analysis_leaves_the_time_out`
- **Eq. 3 “To enable efficient retrieval and linking, we compute a dense vector representation …”** order and labels of the text that is embedded: official branch `src/amem/memory/official.py:200-205`, `src/amem/memory/official.py:207-239`; tests `tests/test_official_unit.py::test_official_embedded_text_has_labels_and_the_context_first`, `tests/test_official_unit.py::test_official_new_note_is_embedded_with_its_updated_tags`
- **§3.2 “When the constrctd memory note mn is added to the system, we …”** which vector looks for the neighbours of a new note: official branch `src/amem/memory/official.py:207-239`; tests `tests/test_official_unit.py::test_official_neighbors_are_searched_by_content_and_are_five`
- **Eq. 5 “The system then identifies the top-k most relevant memories: Mnear = {mj …”** how many neighbours a new note is compared with: official branch `src/amem/memory/official.py:33-33`; tests `tests/test_official_unit.py::test_official_neighbors_are_searched_by_content_and_are_five`
- **§3.3 “3.3 Memory Evolution After creating links for the new memory, A-M EM …”** whether the first note, which has no neighbours, is asked to evolve: official branch `src/amem/memory/official.py:207-239`; tests `tests/test_official_unit.py::test_official_links_and_evolution_are_one_call_and_the_first_note_is_asked_too`
- **§3.3 “For each memory mj in the nearest 4 n neighbor set Mnear …”** whether evolution may change the keywords of a neighbour: official branch `src/amem/memory/official.py:279-289`; tests `tests/test_official_unit.py::test_official_evolution_changes_context_and_tags_but_no_keywords_and_no_embedding`
- **§3.3 “The evolved memory mj then replaces the original memory mj in the …”** when the embedding of an evolved note is made again: official branch `src/amem/memory/official.py:241-255`, `src/amem/memory/official.py:257-268`; tests `tests/test_official_unit.py::test_official_embeddings_are_made_again_after_a_hundred_evolutions`
- **Eq. 8 “Given a query text q from the current interaction, we first compute …”** what is embedded for a question: official branch `src/amem/memory/official.py:168-180`; tests `tests/test_official_unit.py::test_official_question_is_searched_by_the_keywords_of_the_model`, `tests/test_official_unit.py::test_official_question_is_searched_by_the_raw_reply_if_it_cannot_be_read`
- **Eq. 20 “ROUGE-2 = ∑bigram∈ref min(Countref (bigram), Countcand (bigram)) ∑bigram∈ref Countref (bigram) (20)”** ROUGE-2 as recall or as F value: official branch `src/amem/metrics/official_scores.py:16-41`; tests `tests/test_official_unit.py::test_official_rouge_2_is_the_f_value_after_stemming`
- **Appendix A.5 “A.5 Hyperparameters setting All hyperparameter k values are presented in Table 8.”** which k a question of each category is searched with: official branch `src/amem/memory/official.py:126-268`; tests `tests/test_official_unit.py::test_official_search_has_one_k_for_every_question`
- **Table 8 “Table 8: Selection of k values in retriever across specific categories and …”** which k a question of each category is searched with: official branch `src/amem/memory/official.py:126-268`; tests `tests/test_official_unit.py::test_official_search_has_one_k_for_every_question`
- **Appendix B.3 “You are an AI memory evolution agent responsible for managing and evolving …”** the wording of the evolution prompt: official branch `src/amem/memory/official.py:38-72`; tests `tests/test_official_unit.py::test_official_evolution_prompt_asks_for_lists_of_the_right_length`
- **Appendix B.3 “What specific actions should be taken (strengthen, update_neighbor)?”** an empty list of new tags: official branch `src/amem/memory/official.py:279-289`, `src/amem/memory/official.py:207-239`; tests `tests/test_official_unit.py::test_official_empty_tags_replace_tags_and_a_neighbor_without_tags_stays`

## Where the paper is inconsistent

- Eq. 6 vs its sentence: the text names the link set of the new note m_n, the left side of Eq. 6 is L_i → chose: the sentence: the reply gives the links of the new note m_n; L_i is an index slip, the inputs of Eq. 6 are m_n and its neighbours
- §3.2 and Eq. 6 vs Ps2: §3.2 says the call with Ps2 returns the link set; the printed Ps2 only asks whether the memory should be evolved and gives no reply format → chose: §3.2: a separate link call sends Ps2 word for word, followed by our own added lines that ask which neighbours to connect to and for the JSON reply {"suggested_connections": [ids]}
- Eq. 7 vs Ps3: Eq. 7 writes one call per neighbour m_j; Ps3 has one slot for all neighbours and returns one entry per neighbour for contexts and tags → chose: Ps3, the more specific source: one evolution call per new note; entry j of each neighbourhood list is the update of the j-th neighbour in the order the prompt shows them. A missing or empty entry leaves that neighbour as it is, surplus entries are ignored
- §3.3 vs Ps3: §3.3 lets evolution update context, keywords and tags; the Ps3 reply has no field for the keywords of the neighbours → chose: §3.3: all three are updated. Ps3 is sent word for word and our own added line asks for the extra field new_keywords_neighborhood, one list per neighbour; if it is absent the keywords stay
- Ps3 question 1 vs Ps3 JSON example: the question offers strengthen and update_neighbor, the example lists strengthen, merge and prune → chose: the question: strengthen adds suggested_connections to the links of the new note and replaces the tags of the new note by tags_to_update (when not empty); update_neighbor applies the neighbourhood lists; merge and prune are never defined and change nothing. Nothing changes when should_evolve is false
- Ps3 list sentence vs Ps3 JSON sentence: one sentence asks for a list [[new_memory],[neighbor_memory_1],...], the next for a JSON object → chose: the JSON object: it is the more detailed and comes last; the list sentence stays in the prompt
- Eq. 2 vs Ps1: Eq. 2 gives content, time and template to the model; the printed Ps1 has no slot for the time → chose: both: Ps1 word for word, then after "Content for analysis:" the time and the content of the interaction
- Eq. 3 vs Eq. 7: Eq. 3 defines the embedding from content, keywords, tags and context; evolution changes them and no step says the embedding is computed again → chose: Eq. 3 is the definition: whenever keywords, tags or context of a note change, its embedding is computed again before it is stored, for the neighbours and for the new note
- Eq. 10 vs Figure 2 caption: Eq. 10 returns exactly the k most similar notes, the caption says notes linked to a retrieved note are accessed too → chose: both: the k most similar notes come first, then every note directly linked to one of them (one hop, each note once, in the order of the notes that bring them, not counted in k)
- §4.2 vs Table 8: k=10 in the text, other values per model and category in Table 8 → chose: Table 8 for the models and categories it lists; 10 everywhere else
- §3.2 Eq. 5: the number of neighbours k considered when a note is added is not given apart from the k of retrieval → chose: [ours] the general value k=10 of §4.2 is the default for the neighbours of a new note, separate from the k of a query
- Appendix A.2 Eq. 17: the value of beta of ROUGE-L is not given → chose: [ours] beta = 1, the harmonic mean of recall and precision; it is a parameter
- Appendix A.2: the encoder of SBERT similarity is not named → chose: [ours] the encoder is an argument; the example uses the text encoder of the memory, all-MiniLM-L6-v2
- Appendix A.2: how text is cut into tokens for F1, BLEU-1, ROUGE and METEOR is not given → chose: [ours] lower case, runs of letters and digits; punctuation is dropped; articles are kept; repeated tokens count as often as they appear in both; a score is 0 when either text has no token; words are compared as written, without stems, except in METEOR
- §3.2, Eq. 6: whether a link is seen from both of its notes is not said → chose: [ours] a link joins two notes: it is stored on both, so retrieval of either brings the other; ids that are not among the neighbours shown are dropped
- §3.4, Appendix B: the prompt that answers a question from the retrieved notes is not printed → chose: [ours] a short instruction, the retrieved notes each in the layout of Appendix B.4, then the question; the reply is JSON {"answer": text}
- Eq. 5, Eq. 10: the order of notes with equal similarity is not given → chose: [ours] the note stored first comes first; the similarity with a vector of length zero is 0
- §4.3 and Appendix A.3 vs Tables 1, 5, 6: the text calls numbers Multi-Hop that the tables give under Temporal, and claims a factor of two that Table 1 does not show → chose: the tables
- Appendix A.2 Eq. 21-23: which resources give synonyms and paraphrases for METEOR is not named → chose: [ours] exact words, then Porter stems, then WordNet synonyms, as in the cited METEOR paper [5]; the word resource is an argument; words are cut as in decision 14; each stage aligns as many words as it can and pairs the longest runs first, which does not always give the fewest chunks
- §4.2 and Appendix B: the paper calls its templates system prompts but does not say in which role of a chat they are sent; Eq. 2, 6 and 7 write one input that joins memory and template → chose: [ours] each prompt with its data is one user message, which every chat service accepts, also those that refuse a conversation without a user message
- §3.1 Eq. 2: whether the time of an interaction goes into the analysis prompt → chose: Eq. 2: time and content both follow the template P_s1. [official] memory_layer.py:190 sends the content only
- §3.1 Eq. 3: order and labels of the text that is embedded → chose: Eq. 3: content, keywords, tags, context, joined by spaces. [official] memory_layer.py:553 embeds content, context, keywords, tags with labels, and memory_layer.py:582 another order without labels after 100 evolutions
- §3.2 Eq. 4: which vector looks for the neighbours of a new note → chose: Eq. 4: the embedding e_n of the whole new note. [official] memory_layer.py:586 embeds the content alone
- §3.2 Eq. 5 and §4.2: how many neighbours a new note is compared with → chose: the general k=10 of §4.2, as in decision 11. [official] memory_layer.py:586 takes 5
- §3.2 and §3.3: whether link generation and memory evolution are two calls → chose: §3.2: one call with P_s2 for the links, then one with P_s3 for the evolution. [official] memory_layer.py:587 makes one call that does both; without evolution there are no links
- §3.3: whether evolution may change the keywords of a neighbour → chose: §3.3: context, keywords and tags. [official] memory_layer.py:670 changes tags and context only
- §3.3 and Eq. 3: when the embedding of an evolved note is made again → chose: at once, before the note is stored, as in decision 8. [official] memory_layer.py:556 keeps the old vectors until 100 evolutions have happened
- §3.4 Eq. 8: what is embedded for a question → chose: Eq. 8: the query text itself. [official] test_advanced.py:121 lets the model write keywords from the question and embeds those
- §2 and Figure 2: which end of a link knows it → chose: related notes are interconnected: a link is stored on both notes, as in decision 15. [official] memory_layer.py:651 stores it on the new note only
- Figure 2: how many linked notes come along with the k most similar ones, and in which order → chose: the caption says the linked notes are also accessed and names no limit: all of them, each once, after the k most similar notes. A question can then read more than the whole conversation. [official] memory_layer.py:707 writes each similar note followed by the notes it points to; memory_layer.py:711 stops when about k linked notes are written, so at most 2k with one more for each further note; repeated notes are written again
- Appendix B.3: the wording of the evolution prompt → chose: the text of Appendix B.3 word for word. [official] memory_layer.py:512 also asks whether the memory should evolve, gives the number of neighbours and asks for lists of that length
- Appendix A.2 Eq. 20: ROUGE-2 as recall or as F value → chose: Eq. 20: recall over the word pairs of the reference. [official] utils.py:46 reports the F value, after stemming
- §3.2 and §3.3: whether the first note, which has no neighbours, is asked to evolve → chose: §3.3 evolves the retrieved neighbours: without neighbours nothing is asked. [official] memory_layer.py:587 asks with an empty list, so the tags of the first note can change
- §3.3 and Appendix B.3: an empty list of new tags → chose: an empty entry changes nothing, as in decision 3. [official] memory_layer.py:652 replaces the tags of the new note by the empty list; memory_layer.py:660 leaves a neighbour without a tag entry as it is, also when a new context came for it
- §3.3 and §3.4: whether a search uses the changed text of an evolved note at once or later → chose: [ours] at once: the evolved note is stored with its new embedding, as decision 8 says, so the next search already uses it
- Appendix A.5 and Table 8: which k a question of each category is searched with → chose: Table 8: the value printed for the model and the category, as in decision 10. [official] test_advanced.py:409 holds no table: one k, 10 unless the command line gives another, serves every category of a run

## How closely this follows the paper

Where the paper specifies something, the code does that. Where it gives no value, the paper-era official code is used; where neither does, the choice is ours, and the comment at the value says why. Production concerns the paper does not cover (storage, timeouts, auth, serving) are ours too; where they change results, the difference from the paper's method is measured by a drift test.

How this was checked: every sentence of the paper is on a list (226 requirements, 91 non-requirement rows), each quoted verbatim and verified against the paper text (or its LaTeX source) by a script. Status: 188 implemented with a named test, 2 deviations, 36 out of scope. Prompts are also checked for the paper's exact text. Mutation testing on the implemented requirements' code: 0/0 distinct mutants killed, 0 not noticed by the tests of the requirements they touch.

## Guarantee level per requirement

Each implemented or deviating requirement is graded by which checks *independent of our own reading of the paper* it passed: **A** spec test written before the code by a separate agent + cross-model verification + (output diff against the official code, or reproduced paper number); **B** spec test + cross-model verification; **C** one of the two; **D** neither.

Grades: A 50, B 61, C 19, D 60. Official code diff: 55/67 ✓, 9 differ from the official code on purpose (paper followed), 0 waived, 12 with no counterpart found in the official code. Numeric reproduction: not done.

<details><summary>Per-requirement table</summary>

| Statement of the paper | spec | mutation | diff | verify | repro | grade |
|---|---|---|---|---|---|---|
| Abstract “Following the basic principles of the Zettelkasten method, we designed our memory …” | ✓ | – | – | ✓ | – | **B** |
| Abstract “When a new memory is added, we generate a comprehensive note containing …” | ✓ | – | – | ✓ | – | **B** |
| Abstract “The system then analyzes historical memories to identify relevant connections, establishing links …” | ✓ | – | ✓ | ✓ | – | **A** |
| Abstract “Additionally, this process enables memory evolution – as new memories are integrated, …” | ✓ | – | – | ✓ | – | **B** |
| Abstract “Empirical experiments on six foundation models show superior improvement against existing SOTA …” | ✗ | – | – | ✗ | – | **D** |
| §1 Introduction “In this paper, we introduce a novel agentic memory system, named as …” | ✓ | – | – | ✓ | – | **B** |
| §1 Introduction “For each new memory, we construct comprehensive notes, which integrates multiple representations: …” | ✓ | – | – | ✓ | – | **B** |
| §1 Introduction “Then A-M EM analyzes the historical memory repository to establish meaningful connections …” | ✓ | – | ✗ | residual | – | **C** |
| §1 Introduction “This integration process not only creates new links but also enables dynamic …” | ✓ | – | – | ✓ | – | **B** |
| §1 Introduction “We design an agentic memory update mechanism where new memories automatically trigger …” | ✓ | – | ✓ | ✓ | – | **A** |
| §1 Introduction “Link generation automatically establishes connections between memories by identifying shared attributes and …” | ✓ | – | – | residual | – | **C** |
| §1 Introduction “Memory evolution enables existing memories to dynamically adapt as new experiences are …” | ✓ | – | – | ✓ | – | **B** |
| §1 Introduction “We conduct comprehensive evaluations of our system using a long-term conversational dataset, …” | ✗ | – | – | ✗ | – | **D** |
| §1 Introduction “Moreover, we provide T-SNE visualizations to illustrate the structured organization of our …” | ✗ | – | – | ✗ | – | **D** |
| Figure 2 “Note Attributes: Timestamp … … …” | ✓ | – | – | ✓ | – | **B** |
| Figure 2 “Top-k …” | ✓ | – | ✓ | ✓ | – | **A** |
| Figure 2 “Top-k … 1st Top-k Relative Memory mj … …” | ✓ | – | ✓ | ✓ | – | **A** |
| Figure 2 “Context Keywords Tags Embedding” | ✓ | – | – | ✓ | – | **B** |
| Figure 2 “Context Keywords Tags Embedding Text Query Model Query Embedding Box n+2 Box …” | ✓ | – | ✓ | ✓ | – | **A** |
| Figure 2 “Figure 2: Our A-M EM architecture comprises three integral parts in memory …” | ✓ | – | – | ✓ | – | **B** |
| Figure 2 “During note construction, the system processes new interaction memories and stores them …” | ✓ | – | ✓ | ✓ | – | **A** |
| §3.3 Memory Evolution “The link generation process first retrieves the most relevant historical memories and …” | ✓ | – | conflict | residual | – | **C** |
| §3.3 Memory Evolution “The concept of a ’box’ describes that related memories become interconnected through …” | ✓ | – | – | residual | – | **C** |
| §3.3 Memory Evolution “However, our approach allows individual memories to exist simultaneously within multiple different …” | ✓ | – | – | ✓ | – | **B** |
| §3.3 Memory Evolution “During the memory retrieval stage, we extract query embeddings using a text …” | ✓ | – | conflict | ✓ | – | **B** |
| §3.3 Memory Evolution “When related memory is retrieved, similar memories that are linked within the …” | ✓ | – | – | residual | – | **C** |
| §3.1 “When an agent interacts with its environment, we construct structured memory notes …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 1 “Each memory note mi in our collection M = {m1 , m2 …” | ✓ | – | ✓ | ✓ | – | **A** |
| §3.1 “where ci represents the original interaction content, ti is the timestamp of …” | ✓ | – | – | residual | – | **C** |
| §3.1 “To enrich each memory note with meaningful context beyond its basic content …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 2 “The note construction process involves prompting the LLM with carefully designed templates …” | ✓ | – | conflict | ✓ | – | **B** |
| §3.1 “Following the Zettelkasten principle of atomicity, each note captures a single, self-contained …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 3 “To enable efficient retrieval and linking, we compute a dense vector representation …” | ✓ | – | conflict | residual | – | **C** |
| §3.2 “When the constrctd memory note mn is added to the system, we …” | ✓ | – | ✓ | residual | – | **C** |
| Eq. 4 “For each existing memory note mj ∈ M, we compute a similarity …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 5 “The system then identifies the top-k most relevant memories: Mnear = {mj …” | ✓ | – | ✓ | ✓ | – | **A** |
| §3.2 “Based on these candidate nearest memories, we prompt the LLM to analyze …” | ✓ | – | ✗ | ✓ | – | **B** |
| Eq. 6 “Formally, the link set of memory mn update like: Li ← LLM(mn …” | ✓ | – | conflict | ✓ | – | **B** |
| §3.2 “Each generated link li is structured as: Li = {mi , ..., …” | ✓ | – | – | ✓ | – | **B** |
| §3.3 “3.3 Memory Evolution After creating links for the new memory, A-M EM …” | ✓ | – | conflict | ✓ | – | **B** |
| §3.3 “For each memory mj in the nearest 4 n neighbor set Mnear …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 7 “This evolution process can be formally expressed as: mj ← LLM(mn ∥Mnear …” | ✓ | – | ✗ | ✓ | – | **B** |
| §3.3 “The evolved memory mj then replaces the original memory mj in the …” | ✓ | – | – | ✓ | – | **B** |
| §3.4 Retrieve Relative Memory “3.4 Retrieve Relative Memory In each interaction, our A-M EM performs context-aware …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 8 “Given a query text q from the current interaction, we first compute …” | ✓ | – | conflict | residual | – | **C** |
| Eq. 9 “The system then computes similarity scores between the query embedding and all …” | ✓ | – | ✓ | ✓ | – | **A** |
| §3.4 Retrieve Relative Memory “Then we retrieve the k most relevant memories from the historical memory …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 10 “Mretrieved = {mi ∣rank(sq,i ) ≤ k, mi ∈ M} (10)” | ✓ | – | ✓ | ✓ | – | **A** |
| §4.1 Dataset and Evaluation “4 Experiment 4.1 Dataset and Evaluation To evaluate the effectiveness of instruction-aware …” | ✗ | – | – | ✗ | – | **D** |
| §4.1 Dataset and Evaluation “Besides, we use a new dataset, named DialSim [16], to evaluate the …” | ✗ | – | – | ✗ | – | **D** |
| §4.1 Dataset and Evaluation “For comparison baselines, we compare to LoCoMo [22], ReadAgent [17], MemoryBank [39] …” | ✗ | – | – | ✗ | – | **D** |
| §4.1 Dataset and Evaluation “The detailed introduction of baselines can be found in Appendix A.1 For …” | ✗ | – | – | ✗ | – | **D** |
| Table 1 “5 Table 1: Experimental results on LoCoMo dataset of QA tasks across …” | ✗ | – | – | ✗ | – | **D** |
| Table 1 “Table 1: Experimental results on LoCoMo dataset of QA tasks across five …” | ✗ | – | – | ✗ | – | **D** |
| Table 1 “Results are reported in F1 and BLEU-1 (%) scores.” | ✗ | – | – | ✗ | – | **D** |
| Table 1 “The best performance is marked in bold, and our proposed method A-M …” | ✗ | – | – | ✗ | – | **D** |
| Table 1 “Method 3b Llama 3.2 1b 3b Qwen2.5 1.5b 4o GPT 4o-mini Model …” | ✗ | – | – | ✗ | – | **D** |
| Method “Also, we report the average token length for answering one question.” | ✗ | – | – | ✗ | – | **D** |
| Method “Besides reporting experiment results with four additional metrics (ROUGE-L, ROUGE-2, METEOR, and …” | ✗ | – | – | ✗ | – | **D** |
| §4.2 Implementation Details “4.2 Implementation Details For all baselines and our proposed method, we maintain …” | ✓ | – | – | residual | – | **C** |
| §4.2 Implementation Details “The deployment of Qwen-1.5B/3B and Llama 3.2 1B/3B models 1 2 is …” | ✓ | – | – | ✓ | – | **B** |
| §4.2 Implementation Details “with LiteLLM managing structured output generation.” | ✓ | – | – | ✓ | – | **B** |
| §4.2 Implementation Details “For GPT models, we utilize the official structured output API.” | ✓ | – | – | ✓ | – | **B** |
| §4.2 Implementation Details “In our memory retrieval process, we primarily employ k=10 for top-k memory …” | ✓ | – | ✓ | ✓ | – | **A** |
| §4.2 Implementation Details “while adjusting this parameter for specific categories to optimize performance.” | ✓ | – | – | ✓ | – | **B** |
| §4.2 Implementation Details “For text embedding, we implement the all-minilm-l6-v2 model across all experiments.” | ✓ | – | ✓ | ✓ | – | **A** |
| §4.3 Empricial Results “In our empirical evaluation, we compared A-M EM with four competitive baselines …” | ✗ | – | – | ✗ | – | **D** |
| §4.3 Empricial Results “For non-GPT foundation models, our A-M EM consistently outperforms all baselines across …” | ✗ | – | – | ✗ | – | **D** |
| §4.3 Empricial Results “For GPT-based models, while LoCoMo and MemGPT show strong performance in certain …” | ✗ | – | – | ✗ | – | **D** |
| §4.3 Empricial Results “In addition to experiments on the LoCoMo dataset, we also compare our …” | ✗ | – | – | ✗ | – | **D** |
| §4.3 Empricial Results “A-M EM consistently outperforms all baselines across evaluation metrics, achieving an F1” | ✗ | – | – | ✗ | – | **D** |
| Table 2 “Table 2: Comparison of different memory mechanisms across multiple evaluation metrics on …” | ✗ | – | – | ✗ | – | **D** |
| Table 2 “Method LoCoMo MemGPT A-M EM F1 2.55 1.18 3.45 BLEU-1 3.13 1.07 …” | ✗ | – | – | ✗ | – | **D** |
| Table 3 “Table 3: An ablation study was conducted to evaluate our proposed method …” | ✗ | – | – | ✗ | – | **D** |
| Table 3 “The notation ’w/o’ indicates experiments where specific modules were removed.” | ✗ | – | – | ✗ | – | **D** |
| Table 3 “The notation ’w/o’ indicates experiments where specific modules were removed. The abbreviations …” | ✓ | – | – | ✓ | – | **B** |
| Table 3 “Method w/o LG & ME w/o ME A-M EM Multi Hop F1 …” | ✗ | – | – | ✗ | – | **D** |
| §4.3 Empricial Results “score of 3.45 (a 35% improvement over LoCoMo’s 2.55 and 192% higher …” | ✗ | – | – | ✗ | – | **D** |
| Method “The system requires approximately 1,200 tokens per memory operation, achieving an 85-93% …” | ✗ | – | – | ✗ | – | **D** |
| Method “This substantial token reduction directly translates to lower operational costs, with each …” | ✗ | – | – | ✗ | – | **D** |
| Method “Processing times average 5.4 seconds using GPT-4o-mini” | ✗ | – | – | ✗ | – | **D** |
| Method “Processing times average 5.4 seconds using GPT-4o-mini and only 1.1 seconds with …” | ✗ | – | – | ✗ | – | **D** |
| §4.4 Ablation Study “4.4 Ablation Study To evaluate the effectiveness of the Link Generation (LG) …” | ✗ | – | – | ✗ | – | **D** |
| §4.4 Ablation Study “When both LG and ME modules are removed, the system exhibits substantial …” | ✗ | – | – | ✗ | – | **D** |
| §4.4 Ablation Study “The system with only LG active (w/o ME) shows intermediate performance levels, …” | ✗ | – | – | ✗ | – | **D** |
| §4.4 Ablation Study “Our full model, A-M EM, consistently achieves the best performance across all …” | ✗ | – | – | ✗ | – | **D** |
| §4.5 Hyperparameter Analysis “4.5 Hyperparameter Analysis We conducted extensive experiments to analyze the impact of …” | ✓ | – | – | ✓ | – | **B** |
| §4.5 Hyperparameter Analysis “As shown in Figure 3, we evaluated performance across different k values …” | ✗ | – | – | ✗ | – | **D** |
| Table 4 “Table 4: Comparison of memory usage and retrieval time across different memory …” | ✗ | – | – | ✗ | – | **D** |
| Table 4 “1,000 A-M EM MemoryBank [39] ReadAgent [17] 1.46 1.46 1.46 0.31 ± …” | ✗ | – | – | ✗ | – | **D** |
| Table 4 “10,000 A-M EM MemoryBank [39] ReadAgent [17] 14.65 14.65 14.65 0.38 ± …” | ✗ | – | – | ✗ | – | **D** |
| Table 4 “100,000 A-M EM MemoryBank [39] ReadAgent [17] 146.48 146.48 146.48 1.40 ± …” | ✗ | – | – | ✗ | – | **D** |
| Table 4 “1,000,000 A-M EM MemoryBank [39] ReadAgent [17] 1464.84 1464.84 1464.84 3.70 ± …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “4.6 Scaling Analysis To evaluate storage costs with accumulating memory, we examined …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “We evaluated these three memory systems with identical memory content across four …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “The experimental results reveal key insights about our A-M EM system’s scaling …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “This confirms that A-M EM introduces no additional storage overhead compared to …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “For retrieval time, A-M EM demonstrates excellent efficiency with minimal increases as …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “Even when scaling to 1 million memories, A-M EM’s retrieval time increases …” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “to 3.70µs, representing exceptional performance.” | ✗ | – | – | ✗ | – | **D** |
| §4.6 Scaling Analysis “While MemoryBank shows slightly faster retrieval times, A-M EM maintains comparable performance …” | ✗ | – | – | ✗ | – | **D** |
| Figure 4 “8 20 30 A-mem Base A-mem Base 20 10 10 0 0 …” | ✗ | – | – | ✗ | – | **D** |
| Figure 4 “Base Memory represents A-M EM without link generation and memory evolution.” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.4 Memory Analysis “4.7 Memory Analysis We present the t-SNE visualization in Figure 4 of …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.4 Memory Analysis “Analyzing two dialogues sampled from long-term conversations in LoCoMo [22], we observe …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.4 Memory Analysis “This structural organization is particularly evident in Dialogue 2, where well-defined clusters …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.4 Memory Analysis “In contrast, the baseline memory embeddings display a more dispersed distribution, demonstrating …” | ✗ | – | – | ✗ | – | **D** |
| §5 Conclusions “Through extensive empirical evaluation across six foundation models, we demonstrated that A-M …” | ✗ | – | – | ✗ | – | **D** |
| §6 Limitations “Additionally, while our current implementation focuses on text-based interactions” | ✓ | – | – | ✓ | – | **B** |
| Appendix A.2 Evaluation Metric “A.2 Evaluation Metric The F1 score represents the harmonic mean of precision …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 11 “precision ⋅ recall precision + recall (11) true positives true positives + …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 12 “true positives true positives + false positives (12) F1 = 2 ⋅ …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 13 “F1 = 2 ⋅ where precision = true positives (13) true positives …” | ✓ | – | ✓ | ✓ | – | **A** |
| Appendix A.2 Evaluation Metric “In question-answering systems, the F1 score serves a crucial role in evaluating …” | ✓ | – | – | ✓ | – | **B** |
| Appendix A.2 Evaluation Metric “recall = BLEU-1 [26] provides a method for evaluating the precision of …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 14 “1 BLEU-1 = BP ⋅ exp( ∑ wn log pn ) (14) …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 15 “where 1 BP = { 1−r/c e pn = if c > …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 16 “∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16)” | ✓ | – | ✓ | residual | – | **C** |
| Eq. 16 “∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16) …” | ✓ | – | ✓ | residual | – | **C** |
| Appendix A.2 Evaluation Metric “ROUGE-L [19] measures the longest common subsequence between the generated and reference …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 17 “2 (1 + β )Rl Pl (17) ROUGE-L = Rl + β …” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 18 “LCS(X, Y ) Rl = (18) ∣X∣” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 19 “LCS(X, Y ) (19) ∣Y ∣” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 19 “LCS(X, Y ) (19) ∣Y ∣ where X is reference text, Y …” | ✓ | – | ✓ | ✓ | – | **A** |
| Appendix A.2 Evaluation Metric “Pl = ROUGE-2 [19] calculates the overlap of bigrams between the generated …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 20 “ROUGE-2 = ∑bigram∈ref min(Countref (bigram), Countcand (bigram)) ∑bigram∈ref Countref (bigram) (20)” | ✓ | – | ✓ | residual | – | **C** |
| Appendix A.2 Evaluation Metric “METEOR [5] computes a score based on aligned unigrams between the candidate …” | ✓ | – | – | residual | – | **C** |
| Eq. 21 “METEOR = Fmean ⋅ (1 − Penalty) (21)” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 22 “10P ⋅ R (22) R + 9P” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 23 “ch 3 Penalty = 0.5 ⋅ ( m ) (23)” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 23 “ch 3 Penalty = 0.5 ⋅ ( m ) (23) where P …” | ✓ | – | ✓ | residual | – | **C** |
| Appendix A.2 Evaluation Metric “Fmean = SBERT Similarity [27] measures the semantic similarity between two texts …” | ✓ | – | – | ✓ | – | **B** |
| Eq. 24 “SBERT_Similarity = cos(SBERT(x), SBERT(y)) (24)” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 25 “a⋅b cos(a, b) = (25) ∥a∥∥b∥” | ✓ | – | ✓ | ✓ | – | **A** |
| Eq. 25 “a⋅b cos(a, b) = (25) ∥a∥∥b∥ SBERT(x ) represents the sentence embedding …” | ✓ | – | ✓ | ✓ | – | **A** |
| Appendix A.3 Comparison Results “A.3 Comparison Results Our comprehensive evaluation using ROUGE-2, ROUGE-L, METEOR, and SBERT …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.3 Comparison Results “Our approach requires only 1,200-2,500 tokens, compared to the substantial 16,900 tokens …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.3 Comparison Results “Second, our selective top-k retrieval mechanism facilitates dynamic memory evolution and structured …” | ✓ | – | – | ✓ | – | **B** |
| Appendix A.4 Memory Analysis “A.4 Memory Analysis In addition to the memory visualizations of the first …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.4 Memory Analysis “Through analysis of two dialogues sampled from long-term conversations in LoCoMo[22], we …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.4 Memory Analysis “In contrast, the baseline memory embeddings exhibit a more scattered distribution, indicating …” | ✗ | – | – | ✗ | – | **D** |
| Appendix A.5 “A.5 Hyperparameters setting All hyperparameter k values are presented in Table 8.” | ✓ | – | conflict | ✓ | – | **B** |
| Appendix A.5 “For models that have already achieved state-of-the-art (SOTA) performance with k=10, we …” | ✓ | – | ✓ | ✓ | – | **A** |
| Figure 5 “Figure 5: T-SNE Visualization of Memory Embeddings Showing More Organized Distribution with …” | ✗ | – | – | ✗ | – | **D** |
| Figure 5 “5: T-SNE Visualization of Memory Embeddings Showing More Organized Distribution with A-M …” | ✓ | – | – | ✓ | – | **B** |
| Table 8 “Table 8: Selection of k values in retriever across specific categories and …” | ✓ | – | conflict | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | unmapped | ✓ | – | **B** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Table 8 “Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain …” | ✓ | – | ✓ | ✓ | – | **A** |
| Appendix B.1 “Generate a structured analysis of the following content by: 1. Identifying the …” | ✓ | – | – | ✓ | – | **B** |
| Appendix B.1 “Format the response as a JSON object: { "keywords": [ // several …” | ✓ | – | – | residual | – | **C** |
| Appendix B.2 “You are an AI memory evolution agent responsible for managing and evolving …” | ✓ | – | – | ✓ | – | **B** |
| Appendix B.3 “You are an AI memory evolution agent responsible for managing and evolving …” | ✓ | – | – | residual | – | **C** |
| Appendix B.3 “What specific actions should be taken (strengthen, update_neighbor)?” | ✓ | – | – | ✓ | – | **B** |
| Appendix B.3 “All the above information should be returned in a list format according …” | ✓ | – | – | ✓ | – | **B** |
| Appendix B.3 “Return your decision in JSON format with the following structure: {{ "should_evolve": …” | ✓ | – | – | residual | – | **C** |
| Appendix B.4 (example text of LoCoMo, not copied here) | ✓ | – | – | ✓ | – | **B** |
| Appendix B.4 “memory context: The main topic is the speaker’s new hobby of photography, …” | ✓ | – | – | ✓ | – | **B** |
| Method “memory context: The speaker discusses their creative process in music, highlighting experimentation …” | ✓ | – | – | ✓ | – | **B** |
| form:library “The main fitted or built object can be saved to a file …” | ✓ | – | – | ✓ | – | **B** |
| form:library “An object saved by one process can be loaded and used in …” | ✓ | – | – | ✓ | – | **B** |
| form:library “Public functions reject arguments of the wrong type, shape or range with …” | ✓ | – | – | ✓ | – | **B** |
| form:library “Every public name has a docstring and type annotations, and the README …” | ✓ | – | – | residual | – | **C** |

</details>

## Open verifier objections (passed, not agreed)

A verifier model still objects to these 25 checks. The gate passed with each objection and its reason on record, which is not agreement. An objection blocks the gate only with evidence (a behavior objection whose reproducing test fails on the code, a coverage objection before one spec-strengthening attempt, a wording objection before one fix), and only until the one allowed re-check or the fix rounds are used up. Their verification cell above reads `residual`. Of the 25: 3 proven defect(s) left open, 7 failing test(s) that code following the paper could not pass, 0 unproven behavior objection(s), 15 coverage, wording or measurement objection(s).

#### Proven defects left open (3)

The verifier's reproducing test fails on the current code. These are known defects, not disagreements: each passed only because the limit named on its line was reached.

- §1 Introduction “Link generation automatically establishes connections between memories by identifying shared attributes and …” (codex, we tried to fix it and its reproducing test still fails): The paper says links identify "shared attributes and similar contextual descriptions" (paper/paper.txt:127-129). Although the link instruction mentions common attributes (repo/src/amem/language/prompts.py:61-64), the prompt formatter includes the new note's context, content, and keywords but omits …
- Appendix B.1 “Format the response as a JSON object: { "keywords": [ // several …” (codex, we tried to fix it and its reproducing test still fails): Appendix B.1 says "At least three keywords" and "At least three tags." repo/src/amem/language/replies.py:66-68 requires only one of each, so `parse_reply` at lines 120-144 accepts two-element lists. The test at repo/tests/test_language_unit.py:71-76 even treats one-element lists as valid; the earli…
- Appendix B.3 “Return your decision in JSON format with the following structure: {{ "should_evolve": …” (codex, we tried to fix it and its reproducing test still fails): Appendix B.3 says "Return your decision in JSON format with the following structure" and prints six fields. repo/src/amem/language/replies.py:94-100 defaults five of those fields, and `parse_reply` at lines 120-144 accepts a reply containing only `should_evolve: false`. The schema test at repo/test…

#### Failing tests that code following the paper could not pass (7)

The verifier's test fails, but a judge of another model family read it and found that no code that follows the paper could pass it. They are not counted as defects.

- §3.3 Memory Evolution “The link generation process first retrieves the most relevant historical memories and …” (claude, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): The default path is right: 'first retrieves the most relevant historical memories and then employs an LLM to determine whether connections should be established' matches agentic_memory.py:341-346 and is tested (nearest notes shown, model's choice followed). The failure is in the official variant, w…
- Eq. 8 “Given a query text q from the current interaction, we first compute …” (claude, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): The default path is right: Eq. 8 'e_q = f_enc(q)' is encode_texts(self._encoder, [query]) (agentic_memory.py:231, 260-262), and test_query_goes_through_the_encoder_of_the_notes asserts that exactly the unchanged query is encoded. The earlier issue is mostly fixed: a reply that cannot be read is now…
- §3.3 Memory Evolution “The concept of a ’box’ describes that related memories become interconnected through …” (codex, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): The paper describes related memories becoming interconnected (paper/paper.txt:289-294), and the default reciprocal links at repo/src/amem/memory/_note_changes.py:30-38 are tested. But the required official branch is not exact: official-old/memory_layer.py:647-652 appends every suggested position, i…
- Eq. 16 “∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16)” (codex, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): Eq. 16 sums clipped counts and candidate counts over both i and candidate k (paper/src/neurips_2025.tex:704-705). repo/src/amem/metrics/overlap.py:62-73 accepts only one prediction and calculates one candidate's precision; it cannot calculate the corpus precision for multiple candidates. The Eq. 16 “∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16)” t…
- Eq. 16 “∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16) …” (codex, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): The paper defines h_ik as the count in candidate k and m_ik as the maximum count in any reference (paper/paper.txt:1836-1837), alongside Eq. 16's sum over k (paper/src/neurips_2025.tex:704-705). repo/src/amem/metrics/overlap.py:62-74 handles multiple references for one candidate but has no path for…
- Eq. 20 “ROUGE-2 = ∑bigram∈ref min(Countref (bigram), Countcand (bigram)) ∑bigram∈ref Countref (bigram) (20)” (codex, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): Eq. 20 specifies clipped reference-bigram recall, implemented at repo/src/amem/metrics/overlap.py:157-171. The official snapshot reports stemmed ROUGE-2 F measure at official-old/utils.py:42-48. repo/src/amem/metrics/official_scores.py:16-41 provides that behavior only as a separate function: the r…
- Appendix A.2 Evaluation Metric “METEOR [5] computes a score based on aligned unigrams between the candidate …” (codex, the test asks for a name or choice the paper does not give, or shows an error in the paper itself): The paper explicitly says METEOR considers "synonyms and paraphrases" (paper/paper.txt:1867-1868). repo/src/amem/metrics/meteor.py:38-51 aligns only single words by exact form, stem, or synonym, while repo/src/amem/providers/wordnet_lexicon.py:61-72 removes multiword lemmas. A phrase paraphrase rep…

#### Coverage, wording and measurement objections (15)

What is disputed is a test, a label or a measurement command, not an observed behavior.

- §3.3 Memory Evolution “When related memory is retrieved, similar memories that are linked within the …” (claude, left open after the allowed fix rounds): The behavior is right in both modes. Default: 'similar memories that are linked within the same box are also automatically accessed' (paper.txt:296-297) is agentic_memory.py:266-276 with _note_collection.py:64-75, and test_linked_notes_follow_the_most_similar_ones checks it well. Official branch: o…
- Eq. 3 “To enable efficient retrieval and linking, we compute a dense vector representation …” (claude, left open after the allowed fix rounds): The default path is right and tested: note.py:76-82 joins c, K, G, X in the order of Eq. 3 (paper.txt:358) without the time, and agentic_memory.py:320-328 and 354-362 encode it at creation and after evolution. The earlier official defect is fixed: official.py:235-237 embeds the new note again with …
- §3.2 “When the constrctd memory note mn is added to the system, we …” (claude, left open after the allowed fix rounds): The behavior is right in both modes. Default: 'we first leverage its semantic embedding for similarity-based retrieval' (paper.txt:371-372) is _find_nearest(note.embedding, ...) before the link call (agentic_memory.py:345-349), and test_candidates_are_the_most_similar_notes and test_embedding_comes…
- §4.2 Implementation Details “4.2 Implementation Details For all baselines and our proposed method, we maintain …” (claude, left open after the allowed fix rounds): The earlier issue is not resolved by code. The paper says 'For all baselines and our proposed method, we maintain consistency by employing identical system prompts as detailed in Appendix B' (paper.txt:901-902). The proposed-method half holds: prompts.py:23-94 carries the Appendix B templates, and …
- Eq. 20 “ROUGE-2 = ∑bigram∈ref min(Countref (bigram), Countcand (bigram)) ∑bigram∈ref Countref (bigram) (20)” (claude, left open after the allowed fix rounds): The default follows Eq. 20: overlap.py:167-171 divides the clipped bigram matches by the number of reference bigrams, tested by test_share_of_reference_bigrams and test_repeated_bigram. The official formula is also right: official_scores.py:30-41 gives the F value over stemmed pairs, as official-ol…
- Eq. 23 “ch 3 Penalty = 0.5 ⋅ ( m ) (23) where P …” (claude, left open after the allowed fix rounds): The quote is met: 'P is precision, R is recall, ch is number of chunks, and m is number of matched unigrams' corresponds to meteor.py:143-147 and :119-122, and test_symbols_by_hand, test_blocks_are_the_chunks and test_first_words_apart_are_two_chunks check it. The earlier wording issue is only half…
- Appendix B.3 “You are an AI memory evolution agent responsible for managing and evolving …” (claude, left open after the allowed fix rounds): The default path is right. MEMORY_EVOLUTION_PROMPT (prompts.py:67-94) matches Ps3 word for word against paper.txt:3178-3208 and neurips_2025.tex:1089-1111. It fills context, content, keywords and neighbours, and tests check the text sent by add(). The official branch text (official.py:38-72) also m…
- `the production check-store_parity` (claude, left open after the allowed fix rounds): The earlier issue is not fixed. stores.py:59-80 runs the same scenario on the real InMemoryNoteStore and SqliteNoteStore, and both printed values are computed. But 8 of the 12 compared items are memory.notes and memory.retrieve (64-65), which come from the memory's in-process collection and not fro…
- `the comparison with the authors' code` (claude, left open after the allowed fix rounds): The runners are sound: run_official.py and run_ours.py pass the case inputs to the real official and product code and write its output. The whole case runs with the default fidelity 'paper' (run_ours.py:36, 160-168), and both sides count work through stand_ins.describe_whole:106-111. The earlier is…
- §1 Introduction “Then A-M EM analyzes the historical memory repository to establish meaningful connections …” (codex, left open after the allowed fix rounds): The paper requires connections based on "semantic similarities and shared attributes" (paper/paper.txt:114-118). repo/src/amem/language/prompts.py:61-64 instructs the model to use common attributes and similar contexts, and repo/src/amem/memory/agentic_memory.py:273-294 sends that prompt. But repo/…
- §3.1 “where ci represents the original interaction content, ti is the timestamp of …” (codex, left open after the allowed fix rounds): The paper defines content, timestamp, generated keywords, tags, context, and linked memories (paper/paper.txt:344-347). repo/src/amem/notes/note.py:14-56 stores those fields, but the test_§3.1 “where ci represents the original interaction content, ti is the timestamp of …”_ tests at repo/tests/spec/test_agentic_memory.py:335-362 assert links and original content only. None asse…
- §4.2 Implementation Details “4.2 Implementation Details For all baselines and our proposed method, we maintain …” (codex, left open after the allowed fix rounds): The paper says "For all baselines and our proposed method" the system prompts are identical (paper/paper.txt:901-902). The Appendix B templates appear in repo/src/amem/language/prompts.py:23-94, but repo/tests/spec/test_agentic_memory_p4__prompts.py:279-292 compares only variants of the proposed me…
- form:library “Every public name has a docstring and type annotations, and the README …” (codex, left open after the allowed fix rounds): The earlier annotation defect is fixed: `REFERENCE: str` appears at repo/src/amem/demo/conversation.py:22. However, the requirement says "Every public name has a docstring and type annotations," while the checks at repo/tests/spec/test_agentic_memory_p2__library.py:19-35 and :48-62 inspect exported…
- `the production check-bench` (codex, left open after the allowed fix rounds): The earlier issue remains. repo/tools/prod/bench.py:61-73 measures product retrieve and add latency at 10,000 notes and prints p95 values, but computes no throughput or throughput target. Its target comparison therefore does not measure the requested latency-and-throughput goal.
- `the comparison with the authors' code` (codex, left open after the allowed fix rounds): The runners call product and official methods and write their outputs (repo/diff/run_ours.py:239-249; repo/diff/run_official.py:334-346); whole uses the default paper fidelity and shared work calculation (repo/diff/run_ours.py:36,105-107; repo/diff/stand_ins.py:106-111). But case coverage still fai…

## Open review findings

A reviewer raised these and they were not fixed within the allowed rounds. They are open, not resolved, and are listed here as known limitations.

- (important) src/amem/language/replies.py:50 Appendix B.1 asks for at least three keywords and three tags. This validator accepts one of each, so the batch does not fully fix Appendix B.1 “Format the response as a JSON object: { "keywords": [ // several …”. No numbered recorded choice permits fewer. **Why it stays:** `add` does not ask the model again, so refusing a reply with one or two keywords would lose the turn. README.md says how often it happened.
- (important) src/amem/language/replies.py:89 A reply with should_evolve=true and actions=[] passes validation, then performs no evolution. Checking that the field is present does not ensure the decision names an action. **Why it stays:** a reply that names no action changes no other note, and refusing it would lose the turn, because `add` does not ask the model again.

Findings of those reviews that the implementer fixed later (no reviewer looked at them again):

- (important) src/amem/language/replies.py:80 Appendix B.3 “Return your decision in JSON format with the following structure: {{ "should_evolve": …” remains open: with should_evolve=true and actions present, the parser still accepts replies missing suggested_connections, tags_to_update, new_context_neighborhood, or new_tags_neighborhood, although Appendix B.3 prints those fields in its JSON struc… **Fixed since:** a reply that says to evolve is refused if it lacks any of the six printed fields. (`tests/test_language_unit.py::test_decision_to_evolve_needs_every_printed_field`)

## Known limitations (minor review findings left as they are)

The last independent code review rated these minor: they do not lose or corrupt data, so they were recorded instead of fixed. Each line gives the place, what happens and the suggested fix.

- src/amem/memory/agentic_memory.py:281: AgenticMemory also holds replay, accounting, logging and vector checks (suggested fix: move them to a private module)

Minor findings of that review that the implementer fixed later:

- src/amem/memory/_note_collection.py:75: a link to a note that is not in the store makes retrieve fail with KeyError → links to notes that are not in the store are passed over
- src/amem/stores/sqlite_store.py:173: a damaged row raises JSONDecodeError and not StoreError → a damaged row raises StoreError that names the note, with a test
- src/amem/memory/agentic_memory.py:165: the replies of a failed add are kept in one slot that the next add overwrites → replies of unfinished adds are kept per interaction, up to a limit
- src/amem/memory/agentic_memory.py:173: after a crash between commit and return the caller cannot tell and adds the interaction twice → the README says that a crash right after storing can lead to a second copy
- src/amem/memory/agentic_memory.py:258: a new variant needs edits in two files and forgetting one is silent → one table in the settings maps each variant to its steps
- src/amem/settings/config.py:82: model names of Table 8 and of the providers differ, and an unknown name gives 10 silently → a name that Table 8 does not list still gives 10, and now logs a warning, with a test
- src/amem/memory/agentic_memory.py:297: usage misses calls whose reply the provider rejects → the error carries the tokens of the rejected reply and the usage counts the call, with tests
- src/amem/memory/_note_changes.py:49: unknown link ids and actions vanish without a log line → unknown link ids and actions without an effect are logged
- src/amem/metrics/semantic.py:29: the check of encoder output exists twice with different rules → all callers use one check of the encoder's output
- .github/workflows/ci.yml:24: CI does not run the store checks with several processes → CI runs the check with several writers

Production checks (each must print measured values):

- `lint` exit 0: errors=0, unformatted=0
- `typecheck` exit 0: errors=0, paths=1
- `security_scan` exit 0: known_vulnerabilities=0, known_vulnerabilities_waived=0, packages_audited=98, bandit_high=0, bandit_medium=0, bandit_files=34, bandit_waived=0
- `install` exit 0: built=1, installed=1
- `public_api` exit 0: public_symbols=19, untyped=0, undocumented=0
- `install_smoke` exit 0: api_calls=4, failures=0
- `migrations` exit 0: failed_steps=0
- `store_parity` exit 0: scenarios=12, mismatches=0
- `scale` exit 0: replicas=4, inconsistencies=0, notes=60
- `bench` exit 0: notes=10000, dimension=384, p95_ms=1.81, add_p95_ms=9.28, target_missed=0

Spec disputes raised during implementation: 18 (12 test fixed, 6 test kept).

## Code quality (static evaluation)

Scored by the evaluate-code script on five areas; the gate requires every scored area ≥ 75 and the overall ≥ 85. Overall **89.8**. 0 score correction(s) were accepted, each only after every cross-model verifier agreed the script misjudged that item.

| area | score |
|---|---|
| coding habits | 88.8 |
| readability | 91.0 |
| structure | 96.3 |
| collaboration | 85.3 |
| performance and stability | 87.9 |

Scope: the product package `src/amem` and its tests. Measurement and tooling code outside it (diff, repro, benchmark scripts) was scored separately and does not gate: overall 83.0.

## Taken from the paper

- **Abstract**
  - Following the basic principles of the Zettelkasten method, we designed our memory system to create interconnected knowledge networks throug… → [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41), [`src/amem/memory/_note_collection.py:64-75`](src/amem/memory/_note_collection.py#L64-L75)
  - When a new memory is added, we generate a comprehensive note containing multiple structured attributes, including contextual descriptions, … → [`src/amem/memory/agentic_memory.py:319-333`](src/amem/memory/agentic_memory.py#L319-L333), [`src/amem/language/replies.py:67-80`](src/amem/language/replies.py#L67-L80)
  - The system then analyzes historical memories to identify relevant connections, establishing links where meaningful similarities exist. → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41)
  - Additionally, this process enables memory evolution - as new memories are integrated, they can trigger updates to the contextual representa… → [`src/amem/memory/_note_changes.py:44-72`](src/amem/memory/_note_changes.py#L44-L72), [`src/amem/memory/_note_changes.py:92-104`](src/amem/memory/_note_changes.py#L92-L104)
  - Empirical experiments on six foundation models show superior improvement against existing SOTA baselines. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
- **§1 Introduction**
  - In this paper, we introduce a novel agentic memory system, named as A-M EM, for LLM agents that enables dynamic memory structuring without … → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41)
  - For each new memory, we construct comprehensive notes, which integrates multiple representations: structured textual attributes including s… → [`src/amem/notes/note.py:14-61`](src/amem/notes/note.py#L14-L61)
  - Then A-M EM analyzes the historical memory repository to establish meaningful connections based on semantic similarities and shared attribu… → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41)
  - This integration process not only creates new links but also enables dynamic evolution when new memories are incorporated, they can trigger… → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/_note_changes.py:44-72`](src/amem/memory/_note_changes.py#L44-L72)
  - We design an agentic memory update mechanism where new memories automatically trigger two key operations: link generation and memory evolut… → [`src/amem/memory/agentic_memory.py:153-190`](src/amem/memory/agentic_memory.py#L153-L190), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Link generation automatically establishes connections between memories by identifying shared attributes and similar contextual descriptions. → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41)
  - Memory evolution enables existing memories to dynamically adapt as new experiences are analyzed, leading to the emergence of higher-order p… → [`src/amem/memory/_note_changes.py:44-72`](src/amem/memory/_note_changes.py#L44-L72), [`src/amem/memory/_note_changes.py:92-104`](src/amem/memory/_note_changes.py#L92-L104)
  - We conduct comprehensive evaluations of our system using a long-term conversational dataset, comparing performance across six foundation mo… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Moreover, we provide T-SNE visualizations to illustrate the structured organization of our agentic memory system. → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **Figure 2**
  - Note Attributes: Timestamp ... ... ... → [`src/amem/notes/note.py:14-61`](src/amem/notes/note.py#L14-L61)
  - Top-k ... → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/memory/_note_collection.py:52-62`](src/amem/memory/_note_collection.py#L52-L62)
  - Top-k ... 1st Top-k Relative Memory mj ... ... → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/_note_collection.py:52-62`](src/amem/memory/_note_collection.py#L52-L62)
  - Context Keywords Tags Embedding → [`src/amem/notes/note.py:14-61`](src/amem/notes/note.py#L14-L61)
  - Context Keywords Tags Embedding Text Query Model Query Embedding Box n+2 Box n Action Content Note Memory Retrieval Box n+1 Retrieve Conver… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/language/_encoding.py:14-40`](src/amem/language/_encoding.py#L14-L40), [`src/amem/memory/agentic_memory.py:262-264`](src/amem/memory/agentic_memory.py#L262-L264)
  - Figure 2: Our A-M EM architecture comprises three integral parts in memory storage. → [`src/amem/memory/agentic_memory.py:153-190`](src/amem/memory/agentic_memory.py#L153-L190), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - During note construction, the system processes new interaction memories and stores them as notes with multiple attributes. → [`src/amem/memory/agentic_memory.py:153-190`](src/amem/memory/agentic_memory.py#L153-L190), [`src/amem/memory/agentic_memory.py:319-333`](src/amem/memory/agentic_memory.py#L319-L333)
- **§3.3 Memory Evolution**
  - The link generation process first retrieves the most relevant historical memories and then employs an LLM to determine whether connections … → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - The concept of a 'box' describes that related memories become interconnected through their similar contextual descriptions, analogous to th… → [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41), [`src/amem/memory/agentic_memory.py:266-276`](src/amem/memory/agentic_memory.py#L266-L276)
  - However, our approach allows individual memories to exist simultaneously within multiple different boxes. → [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41), [`src/amem/memory/agentic_memory.py:266-276`](src/amem/memory/agentic_memory.py#L266-L276)
  - During the memory retrieval stage, we extract query embeddings using a text encoding model and search the memory database for relevant matc… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/language/_encoding.py:14-40`](src/amem/language/_encoding.py#L14-L40), [`src/amem/memory/agentic_memory.py:262-264`](src/amem/memory/agentic_memory.py#L262-L264)
  - When related memory is retrieved, similar memories that are linked within the same box are also automatically accessed. → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/memory/_note_collection.py:64-75`](src/amem/memory/_note_collection.py#L64-L75), [`src/amem/memory/agentic_memory.py:266-276`](src/amem/memory/agentic_memory.py#L266-L276)
- **§3.1**
  - When an agent interacts with its environment, we construct structured memory notes that capture both explicit information and LLMgenerated … → [`src/amem/memory/agentic_memory.py:319-333`](src/amem/memory/agentic_memory.py#L319-L333)
  - where ci represents the original interaction content, ti is the timestamp of the interaction, Ki denotes LLM-generated keywords that captur… → [`src/amem/notes/note.py:14-61`](src/amem/notes/note.py#L14-L61)
  - To enrich each memory note with meaningful context beyond its basic content and timestamp, we leverage an LLM to analyze the interaction an… → [`src/amem/memory/agentic_memory.py:319-333`](src/amem/memory/agentic_memory.py#L319-L333)
  - Following the Zettelkasten principle of atomicity, each note captures a single, self-contained unit of knowledge. → [`src/amem/memory/agentic_memory.py:153-190`](src/amem/memory/agentic_memory.py#L153-L190)
- **Eq. 1**
  - Each memory note mi in our collection M = {m1 , m2 , ..., mN } is represented as: mi = {ci , ti , Ki , Gi , Xi , ei , Li } (1) → [`src/amem/notes/note.py:14-61`](src/amem/notes/note.py#L14-L61)
- **Eq. 2**
  - The note construction process involves prompting the LLM with carefully designed templates Ps1 : Ki , Gi , Xi ← LLM(ci ∥ti ∥Ps1 ) (2) → [`src/amem/language/prompts.py:157-169`](src/amem/language/prompts.py#L157-L169), [`src/amem/memory/agentic_memory.py:319-333`](src/amem/memory/agentic_memory.py#L319-L333)
- **Eq. 3**
  - To enable efficient retrieval and linking, we compute a dense vector representation via a text encoder [27] that encapsulates all textual c… → [`src/amem/notes/note.py:64-82`](src/amem/notes/note.py#L64-L82), [`src/amem/memory/agentic_memory.py:319-333`](src/amem/memory/agentic_memory.py#L319-L333)
- **§3.2**
  - When the constrctd memory note mn is added to the system, we first leverage its semantic embedding for similarity-based retrieval. → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Based on these candidate nearest memories, we prompt the LLM to analyze potential connections based on their potential common attributes. → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/language/prompts.py:172-182`](src/amem/language/prompts.py#L172-L182)
  - Each generated link li is structured as: Li = {mi , ..., mk }. → [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41)
- **Eq. 4**
  - For each existing memory note mj ∈ M, we compute a similarity score: sn,j = en ⋅ e j ∣en ∣∣ej ∣ (4) → [`src/amem/notes/similarity.py:61-78`](src/amem/notes/similarity.py#L61-L78), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
- **Eq. 5**
  - The system then identifies the top-k most relevant memories: Mnear = {mj ∣ rank(sn,j ) ≤ k, mj ∈ M} n (5) → [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **Eq. 6**
  - Formally, the link set of memory mn update like: Li ← LLM(mn ∥Mnear ∥Ps2 ) n (6) → [`src/amem/memory/_note_changes.py:19-41`](src/amem/memory/_note_changes.py#L19-L41), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **§3.3**
  - 3.3 Memory Evolution After creating links for the new memory, A-M EM evolves the retrieved memories based on their textual information and … → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - For each memory mj in the nearest 4 n neighbor set Mnear , the system determines whether to update its context, keywords, and tags. → [`src/amem/memory/_note_changes.py:44-72`](src/amem/memory/_note_changes.py#L44-L72), [`src/amem/memory/_note_changes.py:92-104`](src/amem/memory/_note_changes.py#L92-L104)
  - The evolved memory mj then replaces the original memory mj in the memory set M. → [`src/amem/memory/agentic_memory.py:362-370`](src/amem/memory/agentic_memory.py#L362-L370), [`src/amem/memory/_note_collection.py:89-98`](src/amem/memory/_note_collection.py#L89-L98)
- **§3.4 Retrieve Relative Memory**
  - 3.4 Retrieve Relative Memory In each interaction, our A-M EM performs context-aware memory retrieval to provide the agent with relevant his… → [`src/amem/memory/agentic_memory.py:238-260`](src/amem/memory/agentic_memory.py#L238-L260), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - Then we retrieve the k most relevant memories from the historical memory storage to construct a contextually appropriate prompt. → [`src/amem/memory/agentic_memory.py:238-260`](src/amem/memory/agentic_memory.py#L238-L260), [`src/amem/language/prompts.py:198-210`](src/amem/language/prompts.py#L198-L210)
- **Eq. 8**
  - Given a query text q from the current interaction, we first compute its dense vector representation using the same text encoder used for me… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/language/_encoding.py:14-40`](src/amem/language/_encoding.py#L14-L40), [`src/amem/memory/agentic_memory.py:262-264`](src/amem/memory/agentic_memory.py#L262-L264)
- **Eq. 9**
  - The system then computes similarity scores between the query embedding and all existing memory notes in M using cosine similarity: eq ⋅ e i… → [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
- **Eq. 10**
  - Mretrieved = {mi ∣rank(sq,i ) ≤ k, mi ∈ M} (10) → [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
- **§4.1 Dataset and Evaluation**
  - 4 Experiment 4.1 Dataset and Evaluation To evaluate the effectiveness of instruction-aware recommendation in long-term conversations, we ut… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Besides, we use a new dataset, named DialSim [16], to evaluate the effectiveness of our memory system. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - For comparison baselines, we compare to LoCoMo [22], ReadAgent [17], MemoryBank [39] and MemGPT [25]. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - The detailed introduction of baselines can be found in Appendix A.1 For evaluation, we employ two primary metrics: the F1 score to assess a… → [`src/amem/metrics/overlap.py:31-48`](src/amem/metrics/overlap.py#L31-L48), [`src/amem/metrics/overlap.py:51-65`](src/amem/metrics/overlap.py#L51-L65)
- **Table 1**
  - 5 Table 1: Experimental results on LoCoMo dataset of QA tasks across five categories (Multi Hop, Temporal, Open Domain, Single Hop, and Adv… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Table 1: Experimental results on LoCoMo dataset of QA tasks across five categories (Multi Hop, Temporal, Open Domain, Single Hop, and Adver… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Results are reported in F1 and BLEU-1 (%) scores. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - The best performance is marked in bold, and our proposed method A-M EM (highlighted in gray) demonstrates competitive performance across si… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Method 3b Llama 3.2 1b 3b Qwen2.5 1.5b 4o GPT 4o-mini Model LOCOMO R EADAGENT M EMORY BANK M EM GPT A-M EM LOCOMO R EADAGENT M EMORY BANK M… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
- **Method**
  - Also, we report the average token length for answering one question. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Besides reporting experiment results with four additional metrics (ROUGE-L, ROUGE-2, METEOR, and SBERT Similarity), → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:160-174`](src/amem/metrics/overlap.py#L160-L174), [`src/amem/metrics/meteor.py:127-150`](src/amem/metrics/meteor.py#L127-L150), [`src/amem/metrics/semantic.py:12-31`](src/amem/metrics/semantic.py#L12-L31)
  - The system requires approximately 1,200 tokens per memory operation, achieving an 85-93% reduction in token usage compared to baseline meth… → [`src/amem/memory/agentic_memory.py:379-388`](src/amem/memory/agentic_memory.py#L379-L388), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - This substantial token reduction directly translates to lower operational costs, with each memory operation costing less than $0.0003 when … → [`src/amem/memory/agentic_memory.py:379-388`](src/amem/memory/agentic_memory.py#L379-L388), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - Processing times average 5.4 seconds using GPT-4o-mini → [`src/amem/memory/agentic_memory.py:379-388`](src/amem/memory/agentic_memory.py#L379-L388), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - Processing times average 5.4 seconds using GPT-4o-mini and only 1.1 seconds with locally-hosted Llama 3.2 1B on a single GPU. → [`src/amem/memory/agentic_memory.py:379-388`](src/amem/memory/agentic_memory.py#L379-L388), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - memory context: The speaker discusses their creative process in music, highlighting experimentation with genres and the incorporation of el… → [`src/amem/language/prompts.py:117-134`](src/amem/language/prompts.py#L117-L134), [`src/amem/language/prompts.py:198-210`](src/amem/language/prompts.py#L198-L210)
- **§4.2 Implementation Details**
  - 4.2 Implementation Details For all baselines and our proposed method, we maintain consistency by employing identical system prompts as deta… → [`src/amem/language/prompts.py:23-47`](src/amem/language/prompts.py#L23-L47), [`src/amem/language/prompts.py:50-58`](src/amem/language/prompts.py#L50-L58), [`src/amem/language/prompts.py:67-94`](src/amem/language/prompts.py#L67-L94)
  - The deployment of Qwen-1.5B/3B and Llama 3.2 1B/3B models 1 2 is accomplished through local instantiation using Ollama , with LiteLLM manag… → [`src/amem/providers/litellm_model.py:71-95`](src/amem/providers/litellm_model.py#L71-L95)
  - with LiteLLM managing structured output generation. → [`src/amem/providers/litellm_model.py:71-95`](src/amem/providers/litellm_model.py#L71-L95), [`src/amem/providers/_chat_completions.py:16-38`](src/amem/providers/_chat_completions.py#L16-L38)
  - For GPT models, we utilize the official structured output API. → [`src/amem/providers/openai_model.py:46-64`](src/amem/providers/openai_model.py#L46-L64), [`src/amem/providers/_chat_completions.py:16-38`](src/amem/providers/_chat_completions.py#L16-L38)
  - In our memory retrieval process, we primarily employ k=10 for top-k memory selection to maintain computational efficiency, → [`src/amem/settings/config.py:35-35`](src/amem/settings/config.py#L35-L35), [`src/amem/settings/config.py:87-108`](src/amem/settings/config.py#L87-L108)
  - while adjusting this parameter for specific categories to optimize performance. → [`src/amem/settings/config.py:87-108`](src/amem/settings/config.py#L87-L108)
  - For text embedding, we implement the all-minilm-l6-v2 model across all experiments. → [`src/amem/settings/config.py:38-38`](src/amem/settings/config.py#L38-L38), [`src/amem/providers/sentence_encoder.py:28-61`](src/amem/providers/sentence_encoder.py#L28-L61)
- **§4.3 Empricial Results**
  - In our empirical evaluation, we compared A-M EM with four competitive baselines including LoCoMo [22], ReadAgent [17], MemoryBank [39], and… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - For non-GPT foundation models, our A-M EM consistently outperforms all baselines across different categories, demonstrating the effectivene… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - For GPT-based models, while LoCoMo and MemGPT show strong performance in certain categories like Open Domain and Adversial tasks due to the… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - In addition to experiments on the LoCoMo dataset, we also compare our method on the DialSim dataset against LoCoMo and MemGPT. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - A-M EM consistently outperforms all baselines across evaluation metrics, achieving an F1 → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - score of 3.45 (a 35% improvement over LoCoMo's 2.55 and 192% higher than MemGPT's 1.18). → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
- **Table 2**
  - Table 2: Comparison of different memory mechanisms across multiple evaluation metrics on DialSim [16]. → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
  - Method LoCoMo MemGPT A-M EM F1 2.55 1.18 3.45 BLEU-1 3.13 1.07 3.37 ROUGE-L 2.75 0.96 3.54 ROUGE-2 0.90 0.42 3.60 METEOR 1.64 0.95 2.05 SBE… → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
- **Table 3**
  - Table 3: An ablation study was conducted to evaluate our proposed method against the GPT-4o-mini base model. → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - The notation 'w/o' indicates experiments where specific modules were removed. → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - The notation 'w/o' indicates experiments where specific modules were removed. The abbreviations LG and ME denote the link generation module… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Method w/o LG & ME w/o ME A-M EM Multi Hop F1 BLEU-1 9.65 7.09 21.35 15.13 27.02 20.09 Temporal F1 BLEU-1 24.55 19.48 31.24 27.31 45.85 36.… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **§4.4 Ablation Study**
  - 4.4 Ablation Study To evaluate the effectiveness of the Link Generation (LG) and Memory Evolution (ME) modules, we conduct the ablation stu… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - When both LG and ME modules are removed, the system exhibits substantial performance degradation, particularly in Multi Hop reasoning and O… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - The system with only LG active (w/o ME) shows intermediate performance levels, maintaining significantly better results than the version wi… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Our full model, A-M EM, consistently achieves the best performance across all evaluation categories, with particularly strong results in co… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **§4.5 Hyperparameter Analysis**
  - 4.5 Hyperparameter Analysis We conducted extensive experiments to analyze the impact of the memory retrieval parameter k, which controls th… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - As shown in Figure 3, we evaluated performance across different k values (10, 20, 30, 40, 50) on five categories of tasks using GPT-4o-mini… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
- **Table 4**
  - Table 4: Comparison of memory usage and retrieval time across different memory methods and scales. → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - 1,000 A-M EM MemoryBank [39] ReadAgent [17] 1.46 1.46 1.46 0.31 ± 0.30 0.24 ± 0.20 43.62 ± 8.47 → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - 10,000 A-M EM MemoryBank [39] ReadAgent [17] 14.65 14.65 14.65 0.38 ± 0.25 0.26 ± 0.13 484.45 ± 93.86 → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - 100,000 A-M EM MemoryBank [39] ReadAgent [17] 146.48 146.48 146.48 1.40 ± 0.49 0.78 ± 0.26 6,682.22 ± 111.63 → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - 1,000,000 A-M EM MemoryBank [39] ReadAgent [17] 1464.84 1464.84 1464.84 3.70 ± 0.74 1.91 ± 0.31 120,069.68 ± 1,673.39 → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
- **§4.6 Scaling Analysis**
  - 4.6 Scaling Analysis To evaluate storage costs with accumulating memory, we examined the relationship between storage size and retrieval ti… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - We evaluated these three memory systems with identical memory content across four scale points, increasing the number of entries by a facto… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - The experimental results reveal key insights about our A-M EM system's scaling properties: In terms of space complexity, all three systems … → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - This confirms that A-M EM introduces no additional storage overhead compared to baseline approaches. → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - For retrieval time, A-M EM demonstrates excellent efficiency with minimal increases as memory size grows. → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - Even when scaling to 1 million memories, A-M EM's retrieval time increases only from 0.31μs → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - to 3.70μs, representing exceptional performance. → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
  - While MemoryBank shows slightly faster retrieval times, A-M EM maintains comparable performance while providing richer memory representatio… → [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236), [`src/amem/notes/similarity.py:155-175`](src/amem/notes/similarity.py#L155-L175)
- **Figure 4**
  - 8 20 30 A-mem Base A-mem Base 20 10 10 0 0 -10 -10 -20 -20 -20 -10 0 10 20 -20 -10 0 10 20 (a) Dialogue 1 (b) Dialogue 2 Figure 4: T-SNE Vi… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Base Memory represents A-M EM without link generation and memory evolution. → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **Appendix A.4 Memory Analysis**
  - 4.7 Memory Analysis We present the t-SNE visualization in Figure 4 of memory embeddings to demonstrate the structural advantages of our age… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Analyzing two dialogues sampled from long-term conversations in LoCoMo [22], we observe that A-M EM (shown in blue) consistently exhibits m… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - This structural organization is particularly evident in Dialogue 2, where well-defined clusters emerge in the central region, providing emp… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - In contrast, the baseline memory embeddings display a more dispersed distribution, demonstrating that memories lack structural organization… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - A.4 Memory Analysis In addition to the memory visualizations of the first two dialogues shown in the main text, we present additional visua… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - Through analysis of two dialogues sampled from long-term conversations in LoCoMo[22], we observe that A-M EM (shown in blue) consistently p… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - In contrast, the baseline memory embeddings exhibit a more scattered distribution, indicating that memories lack structural organization wi… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **§5 Conclusions**
  - Through extensive empirical evaluation across six foundation models, we demonstrated that A-M EM achieves superior performance compared to … → [`src/amem/memory/agentic_memory.py:101-435`](src/amem/memory/agentic_memory.py#L101-L435)
- **§6 Limitations**
  - Additionally, while our current implementation focuses on text-based interactions → [`src/amem/memory/agentic_memory.py:153-190`](src/amem/memory/agentic_memory.py#L153-L190)
- **Appendix A.2 Evaluation Metric**
  - A.2 Evaluation Metric The F1 score represents the harmonic mean of precision and recall, offering a balanced metric that combines both meas… → [`src/amem/metrics/overlap.py:31-48`](src/amem/metrics/overlap.py#L31-L48)
  - In question-answering systems, the F1 score serves a crucial role in evaluating exact matches between predicted and reference answers. → [`src/amem/metrics/overlap.py:14-28`](src/amem/metrics/overlap.py#L14-L28), [`src/amem/metrics/overlap.py:31-48`](src/amem/metrics/overlap.py#L31-L48)
  - recall = BLEU-1 [26] provides a method for evaluating the precision of unigram matches between system outputs and reference texts: → [`src/amem/metrics/overlap.py:68-103`](src/amem/metrics/overlap.py#L68-L103), [`src/amem/metrics/overlap.py:51-65`](src/amem/metrics/overlap.py#L51-L65), [`src/amem/metrics/overlap.py:114-116`](src/amem/metrics/overlap.py#L114-L116)
  - ROUGE-L [19] measures the longest common subsequence between the generated and reference texts. → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:119-128`](src/amem/metrics/overlap.py#L119-L128)
  - Pl = ROUGE-2 [19] calculates the overlap of bigrams between the generated and reference texts. → [`src/amem/metrics/overlap.py:160-174`](src/amem/metrics/overlap.py#L160-L174)
  - METEOR [5] computes a score based on aligned unigrams between the candidate and reference texts, considering synonyms and paraphrases. → [`src/amem/metrics/meteor.py:39-60`](src/amem/metrics/meteor.py#L39-L60), [`src/amem/providers/wordnet_lexicon.py:33-72`](src/amem/providers/wordnet_lexicon.py#L33-L72), [`src/amem/metrics/meteor.py:74-96`](src/amem/metrics/meteor.py#L74-L96)
  - Fmean = SBERT Similarity [27] measures the semantic similarity between two texts using sentence embeddings. → [`src/amem/metrics/semantic.py:12-31`](src/amem/metrics/semantic.py#L12-L31)
- **Eq. 11**
  - precision ⋅ recall precision + recall (11) true positives true positives + false positives (12) F1 = 2 ⋅ → [`src/amem/metrics/overlap.py:31-48`](src/amem/metrics/overlap.py#L31-L48)
- **Eq. 12**
  - true positives true positives + false positives (12) F1 = 2 ⋅ where precision = → [`src/amem/metrics/overlap.py:31-48`](src/amem/metrics/overlap.py#L31-L48)
- **Eq. 13**
  - F1 = 2 ⋅ where precision = true positives (13) true positives + false negatives → [`src/amem/metrics/overlap.py:31-48`](src/amem/metrics/overlap.py#L31-L48)
- **Eq. 14**
  - 1 BLEU-1 = BP ⋅ exp( ∑ wn log pn ) (14) n=1 where → [`src/amem/metrics/overlap.py:68-103`](src/amem/metrics/overlap.py#L68-L103), [`src/amem/metrics/overlap.py:51-65`](src/amem/metrics/overlap.py#L51-L65), [`src/amem/metrics/overlap.py:114-116`](src/amem/metrics/overlap.py#L114-L116)
- **Eq. 15**
  - where 1 BP = { 1-r/c e pn = if c > r if c ≤ r → [`src/amem/metrics/overlap.py:68-103`](src/amem/metrics/overlap.py#L68-L103), [`src/amem/metrics/overlap.py:51-65`](src/amem/metrics/overlap.py#L51-L65), [`src/amem/metrics/overlap.py:114-116`](src/amem/metrics/overlap.py#L114-L116)
- **Eq. 16**
  - ∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16) → [`src/amem/metrics/overlap.py:68-103`](src/amem/metrics/overlap.py#L68-L103), [`src/amem/metrics/overlap.py:51-65`](src/amem/metrics/overlap.py#L51-L65), [`src/amem/metrics/overlap.py:114-116`](src/amem/metrics/overlap.py#L114-L116)
  - ∑i ∑k min(hik , mik ) ∑i ∑k hik 14 (15) (16) Here, c is candidate length, r is reference length, hik is the count of n-gram i in candidate … → [`src/amem/metrics/overlap.py:68-103`](src/amem/metrics/overlap.py#L68-L103), [`src/amem/metrics/overlap.py:51-65`](src/amem/metrics/overlap.py#L51-L65), [`src/amem/metrics/overlap.py:114-116`](src/amem/metrics/overlap.py#L114-L116)
- **Eq. 17**
  - 2 (1 + β )Rl Pl (17) ROUGE-L = Rl + β 2 Pl → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:119-128`](src/amem/metrics/overlap.py#L119-L128)
- **Eq. 18**
  - LCS(X, Y ) Rl = (18) ∣X∣ → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:119-128`](src/amem/metrics/overlap.py#L119-L128)
- **Eq. 19**
  - LCS(X, Y ) (19) ∣Y ∣ → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:119-128`](src/amem/metrics/overlap.py#L119-L128)
  - LCS(X, Y ) (19) ∣Y ∣ where X is reference text, Y is candidate text, and LCS is the Longest Common Subsequence. → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:119-128`](src/amem/metrics/overlap.py#L119-L128)
- **Eq. 20**
  - ROUGE-2 = ∑bigram∈ref min(Countref (bigram), Countcand (bigram)) ∑bigram∈ref Countref (bigram) (20) → [`src/amem/metrics/overlap.py:160-174`](src/amem/metrics/overlap.py#L160-L174)
- **Eq. 21**
  - METEOR = Fmean ⋅ (1 - Penalty) (21) → [`src/amem/metrics/meteor.py:127-150`](src/amem/metrics/meteor.py#L127-L150)
- **Eq. 22**
  - 10P ⋅ R (22) R + 9P → [`src/amem/metrics/meteor.py:127-150`](src/amem/metrics/meteor.py#L127-L150)
- **Eq. 23**
  - ch 3 Penalty = 0.5 ⋅ ( m ) (23) → [`src/amem/metrics/meteor.py:127-150`](src/amem/metrics/meteor.py#L127-L150), [`src/amem/metrics/meteor.py:121-124`](src/amem/metrics/meteor.py#L121-L124)
  - ch 3 Penalty = 0.5 ⋅ ( m ) (23) where P is precision, R is recall, ch is number of chunks, and m is number of matched unigrams. → [`src/amem/metrics/meteor.py:127-150`](src/amem/metrics/meteor.py#L127-L150), [`src/amem/metrics/meteor.py:121-124`](src/amem/metrics/meteor.py#L121-L124)
- **Eq. 24**
  - SBERT_Similarity = cos(SBERT(x), SBERT(y)) (24) → [`src/amem/metrics/semantic.py:12-31`](src/amem/metrics/semantic.py#L12-L31)
- **Eq. 25**
  - a⋅b cos(a, b) = (25) ∥a∥∥b∥ → [`src/amem/notes/similarity.py:61-78`](src/amem/notes/similarity.py#L61-L78)
  - a⋅b cos(a, b) = (25) ∥a∥∥b∥ SBERT(x ) represents the sentence embedding of text. → [`src/amem/metrics/semantic.py:12-31`](src/amem/metrics/semantic.py#L12-L31), [`src/amem/notes/similarity.py:61-78`](src/amem/notes/similarity.py#L61-L78)
- **Appendix A.3 Comparison Results**
  - A.3 Comparison Results Our comprehensive evaluation using ROUGE-2, ROUGE-L, METEOR, and SBERT metrics demonstrates that A-M EM achieves sup… → [`src/amem/metrics/overlap.py:132-157`](src/amem/metrics/overlap.py#L132-L157), [`src/amem/metrics/overlap.py:160-174`](src/amem/metrics/overlap.py#L160-L174), [`src/amem/metrics/meteor.py:127-150`](src/amem/metrics/meteor.py#L127-L150), [`src/amem/metrics/semantic.py:12-31`](src/amem/metrics/semantic.py#L12-L31)
  - Our approach requires only 1,200-2,500 tokens, compared to the substantial 16,900 tokens needed by LoComo and MemGPT. → [`src/amem/memory/agentic_memory.py:379-388`](src/amem/memory/agentic_memory.py#L379-L388), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
  - Second, our selective top-k retrieval mechanism facilitates dynamic memory evolution and structured organization. → [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360), [`src/amem/memory/agentic_memory.py:216-236`](src/amem/memory/agentic_memory.py#L216-L236)
- **Appendix A.5**
  - A.5 Hyperparameters setting All hyperparameter k values are presented in Table 8. → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - For models that have already achieved state-of-the-art (SOTA) performance with k=10, we maintain this value without further tuning. → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
- **Figure 5**
  - Figure 5: T-SNE Visualization of Memory Embeddings Showing More Organized Distribution with A-M EM (blue) Compared to Base Memory (red) Acr… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
  - 5: T-SNE Visualization of Memory Embeddings Showing More Organized Distribution with A-M EM (blue) Compared to Base Memory (red) Across Dif… → [`src/amem/settings/config.py:111-154`](src/amem/settings/config.py#L111-L154), [`src/amem/memory/agentic_memory.py:335-360`](src/amem/memory/agentic_memory.py#L335-L360)
- **Table 8**
  - Table 8: Selection of k values in retriever across specific categories and model choices. → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84), [`src/amem/settings/config.py:87-108`](src/amem/settings/config.py#L87-L108)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
  - Model GPT-4o-mini GPT-4o Qwen2.5-1.5b Qwen2.5-3b Llama3.2-1b Llama3.2-3b Multi Hop Temporal Open Domain Single Hop Adversial 40 40 10 10 10… → [`src/amem/settings/config.py:41-84`](src/amem/settings/config.py#L41-L84)
- **Appendix B.1**
  - Generate a structured analysis of the following content by: 1. Identifying the most salient keywords (focus on nouns, verbs, and key concep… → [`src/amem/language/prompts.py:23-47`](src/amem/language/prompts.py#L23-L47), [`src/amem/language/prompts.py:157-169`](src/amem/language/prompts.py#L157-L169)
  - Format the response as a JSON object: { "keywords": [ // several specific, distinct keywords that capture key concepts and terminology // O… → [`src/amem/language/replies.py:67-80`](src/amem/language/replies.py#L67-L80), [`src/amem/language/replies.py:134-158`](src/amem/language/replies.py#L134-L158)
- **Appendix B.2**
  - You are an AI memory evolution agent responsible for managing and evolving a knowledge base. Analyze the the new memory note according to k… → [`src/amem/language/prompts.py:50-58`](src/amem/language/prompts.py#L50-L58), [`src/amem/language/prompts.py:172-182`](src/amem/language/prompts.py#L172-L182)
- **Appendix B.3**
  - You are an AI memory evolution agent responsible for managing and evolving a knowledge base. Analyze the the new memory note according to k… → [`src/amem/language/prompts.py:67-94`](src/amem/language/prompts.py#L67-L94), [`src/amem/language/prompts.py:185-195`](src/amem/language/prompts.py#L185-L195)
  - What specific actions should be taken (strengthen, update_neighbor)? → [`src/amem/memory/_note_changes.py:44-72`](src/amem/memory/_note_changes.py#L44-L72)
  - Return your decision in JSON format with the following structure: {{ "should_evolve": true/false, "actions": ["strengthen", "merge", "prune… → [`src/amem/language/replies.py:93-121`](src/amem/language/replies.py#L93-L121)
- **Appendix B.4**
  - (example text of LoCoMo, not copied here) → [`src/amem/language/prompts.py:117-134`](src/amem/language/prompts.py#L117-L134)
  - memory context: The main topic is the speaker's new hobby of photography, highlighting their enjoyment of capturing local scenery, aimed at… → [`src/amem/language/prompts.py:117-134`](src/amem/language/prompts.py#L117-L134)

## Adoption requirements (from the product form, not the paper)

What any production user of this product form needs, whether or not the paper mentions it. Each has its own spec test like a paper requirement; one marked not applicable needed a recorded judgment and is listed under out of scope.

- (library) The main fitted or built object can be saved to a file and loaded back, and the loaded object gives identical results on the same inputs.
- (library) An object saved by one process can be loaded and used in a separate, freshly started Python process with identical results.
- (library) Public functions reject arguments of the wrong type, shape or range with a clear error that names the argument, instead of failing deep ins…
- (library) Every public name has a docstring and type annotations, and the README shows how to call the main entry points with a short runnable exampl…

## Architecture

```mermaid
flowchart LR
  config["config<br/>src/amem/settings/config.py"]
  note["note<br/>src/amem/notes/note.py"]
  similarity["similarity<br/>src/amem/notes/similarity.py"]
  prompts["prompts<br/>src/amem/language/prompts.py"]
  replies["replies<br/>src/amem/language/replies.py"]
  sqlite_store["sqlite_store<br/>src/amem/stores/sqlite_store.py"]
  openai_model["openai_model<br/>src/amem/providers/openai_model.py"]
  litellm_model["litellm_model<br/>src/amem/providers/litellm_model.py"]
  sentence_encoder["sentence_encoder<br/>src/amem/providers/sentence_encoder.py"]
  overlap["overlap<br/>src/amem/metrics/overlap.py"]
  meteor["meteor<br/>src/amem/metrics/meteor.py"]
  semantic["semantic<br/>src/amem/metrics/semantic.py"]
  agentic_memory["agentic_memory<br/>src/amem/memory/agentic_memory.py"]
  config -->|k: int| agentic_memory
  prompts -->|prompt: str| agentic_memory
  agentic_memory -->|request: ModelRequest| openai_model
  openai_model -->|reply: ModelReply| agentic_memory
  agentic_memory -->|request: ModelRequest| litellm_model
  litellm_model -->|reply: ModelReply| agentic_memory
  agentic_memory -->|reply_text: str| replies
  replies -->|reply: StepReply| agentic_memory
  agentic_memory -->|keywords, tags, context| note
  note -->|text: str| agentic_memory
  agentic_memory -->|texts: Sequence[str]| sentence_encoder
  sentence_encoder -->|vectors: list[NDArray]| agentic_memory
  agentic_memory -->|query: NDArray| similarity
  similarity -->|hits: list[RankedVector]| agentic_memory
  agentic_memory -->|notes: Sequence[Note]| sqlite_store
  sqlite_store -->|snapshot: StoreSnapshot| agentic_memory
  agentic_memory -->|answer: Answer| overlap
  agentic_memory -->|answer: Answer| meteor
  agentic_memory -->|answer: Answer| semantic
```

## Where each section is in the code

| Section | Files |
|---|---|
| Abstract | [`replies.py`](src/amem/language/replies.py), [`_note_changes.py`](src/amem/memory/_note_changes.py), [`_note_collection.py`](src/amem/memory/_note_collection.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Appendix A.2 Evaluation Metric | [`meteor.py`](src/amem/metrics/meteor.py), [`overlap.py`](src/amem/metrics/overlap.py), [`semantic.py`](src/amem/metrics/semantic.py), [`wordnet_lexicon.py`](src/amem/providers/wordnet_lexicon.py) |
| Appendix A.3 Comparison Results | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`meteor.py`](src/amem/metrics/meteor.py), [`overlap.py`](src/amem/metrics/overlap.py), [`semantic.py`](src/amem/metrics/semantic.py) |
| Appendix A.4 Memory Analysis | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`config.py`](src/amem/settings/config.py) |
| Appendix A.5 | [`config.py`](src/amem/settings/config.py) |
| Appendix B.1 | [`prompts.py`](src/amem/language/prompts.py), [`replies.py`](src/amem/language/replies.py) |
| Appendix B.2 | [`prompts.py`](src/amem/language/prompts.py) |
| Appendix B.3 | [`prompts.py`](src/amem/language/prompts.py), [`replies.py`](src/amem/language/replies.py), [`_note_changes.py`](src/amem/memory/_note_changes.py) |
| Appendix B.4 | [`prompts.py`](src/amem/language/prompts.py) |
| Eq. 1 | [`note.py`](src/amem/notes/note.py) |
| Eq. 10 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`similarity.py`](src/amem/notes/similarity.py) |
| Eq. 11 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 12 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 13 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 14 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 15 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 16 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 17 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 18 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 19 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 2 | [`prompts.py`](src/amem/language/prompts.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Eq. 20 | [`overlap.py`](src/amem/metrics/overlap.py) |
| Eq. 21 | [`meteor.py`](src/amem/metrics/meteor.py) |
| Eq. 22 | [`meteor.py`](src/amem/metrics/meteor.py) |
| Eq. 23 | [`meteor.py`](src/amem/metrics/meteor.py) |
| Eq. 24 | [`semantic.py`](src/amem/metrics/semantic.py) |
| Eq. 25 | [`semantic.py`](src/amem/metrics/semantic.py), [`similarity.py`](src/amem/notes/similarity.py) |
| Eq. 3 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`note.py`](src/amem/notes/note.py) |
| Eq. 4 | [`similarity.py`](src/amem/notes/similarity.py) |
| Eq. 5 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`similarity.py`](src/amem/notes/similarity.py) |
| Eq. 6 | [`_note_changes.py`](src/amem/memory/_note_changes.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Eq. 7 | [`prompts.py`](src/amem/language/prompts.py), [`_note_changes.py`](src/amem/memory/_note_changes.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Eq. 8 | [`_encoding.py`](src/amem/language/_encoding.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Eq. 9 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`similarity.py`](src/amem/notes/similarity.py) |
| Figure 2 | [`_encoding.py`](src/amem/language/_encoding.py), [`_note_collection.py`](src/amem/memory/_note_collection.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`note.py`](src/amem/notes/note.py) |
| Figure 4 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`config.py`](src/amem/settings/config.py) |
| Figure 5 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`config.py`](src/amem/settings/config.py) |
| Method | [`prompts.py`](src/amem/language/prompts.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`meteor.py`](src/amem/metrics/meteor.py), [`overlap.py`](src/amem/metrics/overlap.py), [`semantic.py`](src/amem/metrics/semantic.py) |
| Table 1 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Table 2 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| Table 3 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`config.py`](src/amem/settings/config.py) |
| Table 4 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`similarity.py`](src/amem/notes/similarity.py) |
| Table 8 | [`config.py`](src/amem/settings/config.py) |
| form:library | [`conversation.py`](src/amem/demo/conversation.py), [`contracts.py`](src/amem/language/contracts.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`_checks.py`](src/amem/notes/_checks.py), [`note.py`](src/amem/notes/note.py), [`sqlite_store.py`](src/amem/stores/sqlite_store.py) |
| §1 Introduction | [`_note_changes.py`](src/amem/memory/_note_changes.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`note.py`](src/amem/notes/note.py), [`config.py`](src/amem/settings/config.py) |
| §3.1 | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`note.py`](src/amem/notes/note.py) |
| §3.2 | [`prompts.py`](src/amem/language/prompts.py), [`_note_changes.py`](src/amem/memory/_note_changes.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| §3.3 | [`_note_changes.py`](src/amem/memory/_note_changes.py), [`_note_collection.py`](src/amem/memory/_note_collection.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| §3.3 Memory Evolution | [`_encoding.py`](src/amem/language/_encoding.py), [`_note_changes.py`](src/amem/memory/_note_changes.py), [`_note_collection.py`](src/amem/memory/_note_collection.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| §3.4 Retrieve Relative Memory | [`prompts.py`](src/amem/language/prompts.py), [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| §4.1 Dataset and Evaluation | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`overlap.py`](src/amem/metrics/overlap.py) |
| §4.2 Implementation Details | [`prompts.py`](src/amem/language/prompts.py), [`_chat_completions.py`](src/amem/providers/_chat_completions.py), [`litellm_model.py`](src/amem/providers/litellm_model.py), [`openai_model.py`](src/amem/providers/openai_model.py), [`sentence_encoder.py`](src/amem/providers/sentence_encoder.py), [`config.py`](src/amem/settings/config.py) |
| §4.3 Empricial Results | [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| §4.4 Ablation Study | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`config.py`](src/amem/settings/config.py) |
| §4.5 Hyperparameter Analysis | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`similarity.py`](src/amem/notes/similarity.py) |
| §4.6 Scaling Analysis | [`agentic_memory.py`](src/amem/memory/agentic_memory.py), [`similarity.py`](src/amem/notes/similarity.py) |
| §5 Conclusions | [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |
| §6 Limitations | [`agentic_memory.py`](src/amem/memory/agentic_memory.py) |

Reproduction: 0 of 0 measured numbers within the stated bound. They come from 0 of the 96 experiments the paper reports; in 0 of these every number is within the bound; not run: states no number to reproduce 43, out of scope 36, not measured 17.

## Experiments not reproduced

| Result in the paper | reason | why |
|---|---|---|
| Table 1 “Method 3b Llama 3.2 1b 3b Qwen2.5 1.5b 4o GPT 4o-mini Model …” | not measured | The code this result is about is here; the reported numbers were not measured |
| §4.3 Empricial Results “For GPT-based models, while LoCoMo and MemGPT show strong performance in certain …” | not measured | The code this result is about is here; the reported numbers were not measured |
| §4.3 Empricial Results “A-M EM consistently outperforms all baselines across evaluation metrics, achieving an F1” | not measured | The code this result is about is here; the reported numbers were not measured |
| Table 2 “Method LoCoMo MemGPT A-M EM F1 2.55 1.18 3.45 BLEU-1 3.13 1.07 …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Table 3 “Method w/o LG & ME w/o ME A-M EM Multi Hop F1 …” | not measured | The code this result is about is here; the reported numbers were not measured |
| §4.3 Empricial Results “score of 3.45 (a 35% improvement over LoCoMo’s 2.55 and 192% higher …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Method “The system requires approximately 1,200 tokens per memory operation, achieving an 85-93% …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Method “This substantial token reduction directly translates to lower operational costs, with each …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Method “Processing times average 5.4 seconds using GPT-4o-mini” | not measured | The code this result is about is here; the reported numbers were not measured |
| Method “Processing times average 5.4 seconds using GPT-4o-mini and only 1.1 seconds with …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Table 4 “1,000 A-M EM MemoryBank [39] ReadAgent [17] 1.46 1.46 1.46 0.31 ± …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Table 4 “10,000 A-M EM MemoryBank [39] ReadAgent [17] 14.65 14.65 14.65 0.38 ± …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Table 4 “100,000 A-M EM MemoryBank [39] ReadAgent [17] 146.48 146.48 146.48 1.40 ± …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Table 4 “1,000,000 A-M EM MemoryBank [39] ReadAgent [17] 1464.84 1464.84 1464.84 3.70 ± …” | not measured | The code this result is about is here; the reported numbers were not measured |
| §4.6 Scaling Analysis “Even when scaling to 1 million memories, A-M EM’s retrieval time increases …” | not measured | The code this result is about is here; the reported numbers were not measured |
| §4.6 Scaling Analysis “to 3.70µs, representing exceptional performance.” | not measured | The code this result is about is here; the reported numbers were not measured |
| Appendix A.3 Comparison Results “Our approach requires only 1,200-2,500 tokens, compared to the substantial 16,900 tokens …” | not measured | The code this result is about is here; the reported numbers were not measured |
| Abstract “Empirical experiments on six foundation models show superior improvement against existing SOTA …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| §1 Introduction “We conduct comprehensive evaluations of our system using a long-term conversational dataset, …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| §1 Introduction “Moreover, we provide T-SNE visualizations to illustrate the structured organization of our …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| §4.1 Dataset and Evaluation “4 Experiment 4.1 Dataset and Evaluation To evaluate the effectiveness of instruction-aware …” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| §4.1 Dataset and Evaluation “Besides, we use a new dataset, named DialSim [16], to evaluate the …” | states no number to reproduce | Gives no number. DialSim was not run. |
| §4.1 Dataset and Evaluation “For comparison baselines, we compare to LoCoMo [22], ReadAgent [17], MemoryBank [39] …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| §4.1 Dataset and Evaluation “The detailed introduction of baselines can be found in Appendix A.1 For …” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| Table 1 “5 Table 1: Experimental results on LoCoMo dataset of QA tasks across …” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| Table 1 “Table 1: Experimental results on LoCoMo dataset of QA tasks across five …” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| Table 1 “Results are reported in F1 and BLEU-1 (%) scores.” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| Table 1 “The best performance is marked in bold, and our proposed method A-M …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| Method “Also, we report the average token length for answering one question.” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| Method “Besides reporting experiment results with four additional metrics (ROUGE-L, ROUGE-2, METEOR, and …” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| §4.3 Empricial Results “In our empirical evaluation, we compared A-M EM with four competitive baselines …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| §4.3 Empricial Results “For non-GPT foundation models, our A-M EM consistently outperforms all baselines across …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| §4.3 Empricial Results “In addition to experiments on the LoCoMo dataset, we also compare our …” | states no number to reproduce | Gives no number. DialSim was not run. |
| Table 2 “Table 2: Comparison of different memory mechanisms across multiple evaluation metrics on …” | states no number to reproduce | Gives no number. DialSim was not run. |
| Table 3 “Table 3: An ablation study was conducted to evaluate our proposed method …” | states no number to reproduce | Describes the setup of the experiments and gives no number. |
| Table 3 “The notation ’w/o’ indicates experiments where specific modules were removed.” | states no number to reproduce | Gives no number. Links and evolution can be turned off, but we did not measure the scores. |
| §4.4 Ablation Study “4.4 Ablation Study To evaluate the effectiveness of the Link Generation (LG) …” | states no number to reproduce | Gives no number. Links and evolution can be turned off, but we did not measure the scores. |
| §4.4 Ablation Study “When both LG and ME modules are removed, the system exhibits substantial …” | states no number to reproduce | Gives no number. Links and evolution can be turned off, but we did not measure the scores. |
| §4.4 Ablation Study “The system with only LG active (w/o ME) shows intermediate performance levels, …” | states no number to reproduce | Gives no number. Links and evolution can be turned off, but we did not measure the scores. |
| §4.4 Ablation Study “Our full model, A-M EM, consistently achieves the best performance across all …” | states no number to reproduce | Gives no number. Links and evolution can be turned off, but we did not measure the scores. |
| §4.5 Hyperparameter Analysis “As shown in Figure 3, we evaluated performance across different k values …” | states no number to reproduce | Gives no number. We did not compare scores for different k. |
| Table 4 “Table 4: Comparison of memory usage and retrieval time across different memory …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| §4.6 Scaling Analysis “4.6 Scaling Analysis To evaluate storage costs with accumulating memory, we examined …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| §4.6 Scaling Analysis “We evaluated these three memory systems with identical memory content across four …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| §4.6 Scaling Analysis “The experimental results reveal key insights about our A-M EM system’s scaling …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| §4.6 Scaling Analysis “This confirms that A-M EM introduces no additional storage overhead compared to …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| §4.6 Scaling Analysis “For retrieval time, A-M EM demonstrates excellent efficiency with minimal increases as …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| §4.6 Scaling Analysis “While MemoryBank shows slightly faster retrieval times, A-M EM maintains comparable performance …” | states no number to reproduce | Gives no number. We did not compare storage and search time with MemoryBank and ReadAgent. |
| Figure 4 “8 20 30 A-mem Base A-mem Base 20 10 10 0 0 …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Figure 4 “Base Memory represents A-M EM without link generation and memory evolution.” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Appendix A.4 Memory Analysis “4.7 Memory Analysis We present the t-SNE visualization in Figure 4 of …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Appendix A.4 Memory Analysis “Analyzing two dialogues sampled from long-term conversations in LoCoMo [22], we observe …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Appendix A.4 Memory Analysis “This structural organization is particularly evident in Dialogue 2, where well-defined clusters …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Appendix A.4 Memory Analysis “In contrast, the baseline memory embeddings display a more dispersed distribution, demonstrating …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| §5 Conclusions “Through extensive empirical evaluation across six foundation models, we demonstrated that A-M …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| Appendix A.3 Comparison Results “A.3 Comparison Results Our comprehensive evaluation using ROUGE-2, ROUGE-L, METEOR, and SBERT …” | states no number to reproduce | Gives no number. Six models and four other methods were not compared; the README has our smaller measurement. |
| Appendix A.4 Memory Analysis “A.4 Memory Analysis In addition to the memory visualizations of the first …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Appendix A.4 Memory Analysis “Through analysis of two dialogues sampled from long-term conversations in LoCoMo[22], we …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Appendix A.4 Memory Analysis “In contrast, the baseline memory embeddings exhibit a more scattered distribution, indicating …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| Figure 5 “Figure 5: T-SNE Visualization of Memory Embeddings Showing More Organized Distribution with …” | states no number to reproduce | Describes a picture and gives no number. We did not draw it. |
| §4.1 Dataset and Evaluation “While previous datasets contain dialogues with around 1K tokens over 4-5 sessions, …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| §4.1 Dataset and Evaluation “The LoCoMo dataset comprises diverse question types designed to comprehensively evaluate different …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| §4.1 Dataset and Evaluation “In total, LoCoMo contains 7,512 question-answer pairs across these categories.” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| §4.1 Dataset and Evaluation “It is question-answering dataset derived from long-term multi-party dialogues.” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| §4.1 Dataset and Evaluation “The dataset is derived from popular TV shows (Friends, The Big Bang …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Method “Besides reporting experiment results with four additional metrics (ROUGE-L, ROUGE-2, METEOR, and …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| §4.5 Hyperparameter Analysis “The results reveal an interesting pattern: while increasing k generally leads to …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Figure 3 “This trend is particularly evident in Multi Hop and Open Domain 7 …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Figure 3 “7 F1 25.87 BLEU-1 27.5 47.5 27.02 26.97 45.0 19.91 19.45 20.19 …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Figure 3 “20 30 k values 40 10 50 44.55 F1 BLEU-1 35 40 …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Figure 3 “Figure 3: Impact of memory retrieval parameter k across different task categories …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.1 Detailed Baselines Introduction “21 13 APPENDIX A Experiment A.1 Detailed Baselines Introduction LoCoMo [22] takes …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.1 Detailed Baselines Introduction “LoCoMo [22] takes a direct approach by leveraging foundation models without memory …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.1 Detailed Baselines Introduction “For each query, it incorporates the complete preceding conversation and questions into …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.1 Detailed Baselines Introduction “ReadAgent [17] tackles long-context document processing through a sophisticated three-step methodology: it …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.1 Detailed Baselines Introduction “MemoryBank [39] introduces an innovative memory management system that maintains and efficiently …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.1 Detailed Baselines Introduction “MemGPT [25] presents a novel virtual context management system drawing inspiration from …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “In our analysis of non-GPT models, specifically Qwen2.5 and Llama 3.2, A-M …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “The Multi-Hop category showcases particularly striking results, where Qwen2.5-15b with A-M EM …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “This pattern of superiority extends consistently across METEOR and SBERT” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 5 “This pattern of superiority extends consistently across METEOR and SBERT 15 Table …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 5 “Results are reported in ROUGE-2 and ROUGE-L scores, abbreviated to RGE-2 and …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 5 “RGE-L. The best performance is marked in bold, and our proposed method …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 5 “Method 1.5b 3b Llama 3.2 1b 3b Qwen2.5 4o GPT 4o-mini Model …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “While LoComo and MemGPT demonstrate strong capabilities in Open Domain and Adversarial …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “Using GPT-4o-mini, A-M EM achieves a ROUGE-L score of 44.27 in Multi-Hop …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “This significant advantage maintains consistency across other metrics, with METEOR scores of …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Appendix A.3 Comparison Results “Besides, we also show the experimental results with different foundational models including …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 6 “16 Table 6: Experimental results on LoCoMo dataset of QA tasks across …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 6 “Results are reported in METEOR and SBERT Similarity scores, abbreviated to ME …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 6 “SBERT. The best performance is marked in bold, and our proposed method …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 6 “1.5b 3b Llama 3.2 1b 3b Qwen2.5 4o GPT 4o-mini Model Method …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 7 “Table 7: Experimental results on LoCoMo dataset of QA tasks across five …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 7 “Results are reported in F1 and BLEU-1 (%) scores with different foundation …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Table 7 “Method Multi Hop F1 BLEU-1 LOCOMO M EM GPT A-M EM 8.58 …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
| Limitations “Answer: [No] Justification: The experiments utilize the API of Large Language Models. …” | out of scope | Not part of this package or not measured: the user excluded data sets, real model calls and the experiments from this run |
<!-- generated:end -->
