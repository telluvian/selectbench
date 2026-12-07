# Data sources and licences

The code in this repo is MIT-licensed. The questions come from these sources and keep their licences.

| Part | File | Licence | What is included here |
|---|---|---|---|
| AA-Omniscience public set, Artificial Analysis ([dataset](https://huggingface.co/datasets/ArtificialAnalysis/AA-Omniscience-Public), [paper](https://arxiv.org/abs/2511.13029)) | `items/omni.jsonl`, `items/prompts.json` | Apache-2.0 | 300 questions with reference answers; AA's answer prompt and grader prompt, verbatim |
| Basic skills, Allen Institute for AI ([dataset](https://huggingface.co/datasets/allenai/basic-skills)) | `items/everyday.jsonl` | ODC-BY | 300 questions with gold answers |
| Logical CommonsenseQA ([dataset](https://huggingface.co/datasets/ojayy/logical-csqa)) | `items/everyday.jsonl` | CC BY 4.0 | 240 questions (validation split) with gold answers |
| XYBench, Allen Institute for AI ([dataset](https://huggingface.co/datasets/allenai/XYBench-dataset), [paper](https://arxiv.org/abs/2609.06842)) | `items/everyday.jsonl` | CC BY-NC-SA 3.0, gated | Item ids and answer order only; the text is downloaded at run time with your Hugging Face token |
| Codeforces ([codeforces.com](https://codeforces.com)) | `items/everyday.jsonl` | Statements belong to Codeforces and the problem authors | Problem ids, links, limits and the sha256 of each prompt; statements are downloaded by `fetch_codeforces.py` |

The XYBench answer prompt in `grade.py` is copied verbatim from XYBench's `prompts.py`.
