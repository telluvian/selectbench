# Data sources and licences

The code in this repo is MIT-licensed. The questions come from these sources and keep their licences.

| Part | File | Licence | What is included here |
|---|---|---|---|
| AA-Omniscience public set, Artificial Analysis ([dataset](https://huggingface.co/datasets/ArtificialAnalysis/AA-Omniscience-Public), [paper](https://arxiv.org/abs/2511.13029)) | `items/omni.jsonl`, `items/prompts.json` | Apache-2.0 | 300 questions with reference answers; AA's answer prompt and grader prompt, verbatim |
| Basic skills, Allen Institute for AI ([dataset](https://huggingface.co/datasets/allenai/basic-skills)) | `items/everyday.jsonl` | ODC-BY | 300 questions with gold answers |
| Logical CommonsenseQA ([dataset](https://huggingface.co/datasets/ojayy/logical-csqa)) | `items/everyday.jsonl` | CC BY 4.0 | 240 questions (validation split) with gold answers |
| Coding: 2026 contest problems from Kattis, ICPC and European and Swedish olympiads (BAPC, DAPC, BOI, CEOI, EGOI, FPC, GCPC, NWERC, Swedish Olympiad, UAPC, UKIEPC and others) | [CODING FILES] | CC BY-SA 3.0 | 210 problems with their statements, tests and official validators |
| Coding: DataBounty 2026 verified coding datasets | [CODING FILES] | CC BY 4.0 | 90 tasks: Python functions, regex, execution tracing and data transformation |
| Coding: Enterprise PostgreSQL Text-to-SQL Benchmark 2026 | [CODING FILES] | Apache-2.0 | 50 questions with their database schemas and data |
| Coding: SKONML Code Contract Repair Holdout 2026 | [CODING FILES] | MIT | 10 debugging tasks with their contract tests |

**CC BY-SA 3.0 problems.** The contest problems are © their contests and problem authors and are shared under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Our copies are reformatted as benchmark prompts and keep that licence: if you adapt them, share the result under the same licence and credit the original contest.
