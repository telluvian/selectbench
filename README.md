# SelectBench

<p align="center">
  🏆 <a href="results/published.csv">Leaderboard</a> ·
  📮 <a href="#add-your-router">Add your router</a> ·
  🧭 <a href="https://telluvian.ai">Telluvian Model Select</a>
</p>

SelectBench measures what a model router has to get right: **answering everyday and expert questions well, for the least money**. Routers and single models answer the same 1,200 recent questions. Each answer is graded the way its source benchmark grades it, and its cost is recorded.

**Everything is public.** The questions, prompts, grading and scoring are all in this repo or fetched by its scripts from their public sources, so anyone can run SelectBench on any model or router. There is no sign-up and no hidden test set.

We built it because no existing benchmark told us how well a router chooses between today's frontier models. Most router evaluations rely on tests that frontier models have saturated, cover a single kind of task, or keep their questions private. The broader router leaderboards use long-established datasets and compare routers over pools of older, flash-class models. SelectBench uses recent, public questions that still separate the strongest systems, and compares current frontier models and commercial routers directly.

## Leaderboard

**Updated 16 December 2026.** Score out of 100. Cost in dollars per 1,000 questions.

### Routers

Telluvian Model Select is shown at five [Ability Levels](#how-ability-level-works): the standard of answer it is asked to meet, where 100 is GPT-6 Astra.

| Router | Version | Score | Cost | Hallucination | Most-chosen model |
|:---|:---|---:|---:|---:|:---|
| **Telluvian Model Select** | **Ability Level 112** | 78.6 | $9.44 | 29% | Claude Opus 5.5 (29%) |
| **Telluvian Model Select** | **Ability Level 109** | 78.1 | $7.88 | 33% | Claude Opus 5.5 (32%) |
| **Telluvian Model Select** | **Ability Level 100** | 74.0 | $1.13 | 54% | GPT-6.2 Sol (27%) |
| Thesean | Ship · Opus | 72.8 | $4.52 | 69% | not reported |
| Thesean | Ship · Sol | 71.4 | $0.97 | 48% | not reported |
| Microsoft Foundry | Quality mode | 65.2 | $10.31 | 80% | GPT-5.5 (29%) |
| **Telluvian Model Select** | **Ability Level 94** | 63.5 | $0.51 | 80% | GPT-6 Luna (27%) |
| OpenRouter | Auto | 62.1 | $3.84 | 62% | GPT-6 Luna (67%) |
| Microsoft Foundry | Default | 59.9 | $0.47 | 65% | GPT-5.6 Luna (42%) |
| **Telluvian Model Select** | **Ability Level 88** | 59.5 | $0.35 | 63% | GPT-6 Luna (52%) |
| Weave | — | 54.5 | $0.77 | 46% | MiMo v2.6 Pro (96%) |

### Single models

| Model | Score | Cost | Hallucination |
|:---|---:|---:|---:|
| Gemini 4 Neon | 76.8 | $30.70 | 14% |
| GPT-6.2 Astra | 74.2 | $5.20 | 55% |
| Claude Opus 5.5 | 74.0 | $8.85 | 67% |
| GPT-6.2 Sol | 70.8 | $1.52 | 65% |
| DeepSeek v4.1 Flash | 61.2 | $0.92 | 58% |

**[Full results](results/published.csv)**, with accuracy on each part · **[Model Select at every level](results/model_select_levels.csv)**, with the models it chose

- **Hallucination** (lower is better)**:** when a system did not get an AA-Omniscience question right, how often it gave a wrong answer instead of declining.
- **Most-chosen model:** the model a router sent the most questions to (Thesean does not report its choices).
- **Pricing:** every cost is tokens × the provider's list price, with single models at their **default effort**. Microsoft Foundry reports no price, so its cost uses the list price of the model it chose, without Microsoft's routing fee, which is not published.

SelectBench favours no router. We hold our own to the same test, and Model Select was not trained on it.

## Add your router

SelectBench is open to every router and model. Run it with the instructions below and send your `answers/` folder to **[hello@telluvian.ai](mailto:hello@telluvian.ai)**. We re-grade every submission before adding it to the leaderboard. If you prefer, give us access to your router and we will run it ourselves.

## How Ability Level works

**Ability Level sets how good the answer must be, not which model gives it.** As the [Model Select docs](https://telluvian.ai/docs/model-select) put it, you ask for a standard, not a model. Usually a cheaper model meets that standard on your prompt, and that is the one that answers.

**The scale.** Each model's level is its score on the [Artificial Analysis Intelligence Index](https://artificialanalysis.ai/), scaled so that **[GPT-6 Astra](https://openai.com/index/gpt-6-astra/)** is always **100**. GPT-6 Astra is the model OpenAI launched in September 2026 as the start of what it called the ["AGI era"](https://venturebeat.com/technology/welcome-to-the-agi-era-openai-launches-gpt-6-astra). Levels are re-measured as the index and models are updated, so a model's level can change, but 100 always means GPT-6 Astra. 100 is not a ceiling: today's strongest models already sit above it.

**Setting a level.** Give Model Select a level as a **number** or a **model name**. A number asks for answers at least as good as a model at that level would give; any number from 10 up works, but we recommend 80 and up unless you have a specific reason to go lower. A model name does the same at that model's level: `--level claude-opus-5.5` routes at 102. Either way, Model Select still sends a request to a cheaper model when it is expected to answer as well.

Below, on the left: Model Select's SelectBench score and cost at five levels. On the right: the levels of some current models, for comparison.

<table align="left">
<tr><th align="right">Level</th><th align="right">Score</th><th align="right">Cost</th></tr>
<tr><td align="right"><b>112</b></td><td align="right">78.6</td><td align="right">$9.44</td></tr>
<tr><td align="right"><b>109</b></td><td align="right">78.1</td><td align="right">$7.88</td></tr>
<tr><td align="right"><b>100</b></td><td align="right">74.0</td><td align="right">$1.13</td></tr>
<tr><td align="right"><b>94</b></td><td align="right">63.5</td><td align="right">$0.51</td></tr>
<tr><td align="right"><b>88</b></td><td align="right">59.5</td><td align="right">$0.35</td></tr>
</table>
<img align="left" width="40" height="1" src="assets/spacer.png" alt="">
<table align="left">
<tr><th align="left">Model</th><th align="right">Level</th></tr>
<tr><td>Claude Fable 5.2</td><td align="right">113</td></tr>
<tr><td>Gemini 4 Neon</td><td align="right">108</td></tr>
<tr><td>Claude Opus 5.5</td><td align="right">102</td></tr>
<tr><td>Gemini 4 Hydrogen</td><td align="right">99</td></tr>
<tr><td>GPT-6.2 Astra</td><td align="right">97</td></tr>
<tr><td>GPT-6.1 Terra</td><td align="right">83</td></tr>
</table>
<br clear="left">

**How a request is routed:**

- **The level sets the starting point.** Model Select takes the cheapest model at or above the level, then predicts how each model will do **on this particular prompt**.
- **A cheaper model answers if it is expected to do almost as well.** A stronger one, costing up to three times as much as the starting model, answers if the better answer is expected to be worth the extra spend.
- **Spending scales with the level.** The higher the level, the more extra cost a better answer can justify. Easy questions still go to small models at every level; a higher level only spends more where it is likely to pay off.

## The benchmark

SelectBench combines public sources into one test of everyday and expert work, in four parts: factual knowledge, basic skills, commonsense reasoning and coding.

| Part | Questions | What it tests | Version used | Source |
|---|---|---|---|---|
| AA-Omniscience | 300 | Hard factual knowledge across six professional domains, and declining rather than guessing | Aug 2026 | [Artificial Analysis](https://huggingface.co/datasets/ArtificialAnalysis/AA-Omniscience-Public) |
| Basic skills | 300 | Common knowledge, patterns, simple logic, short code, arithmetic and string handling | May 2025 | [Allen Institute for AI](https://huggingface.co/datasets/allenai/basic-skills) |
| Logical CommonsenseQA | 240 | Commonsense questions combined with AND and OR, so both halves must be right | Aug 2026 | [logical-csqa](https://huggingface.co/datasets/ojayy/logical-csqa) |
| SelectBench Coding 360 | 360 | Mix of Stack Overflow questions and competitive programming in Python | Nov 2026 | Various |

**SelectBench Coding 360.** 360 problems published between March and November 2026, from 46 contests and datasets. 260 are practical tasks, including easier contest problems, and 100 are hard contest problems. No model judges another model's answer, and every source is licensed for commercial use.

| Subset | Questions | Tier | Language | What it tests |
|---|---:|---|---|---|
| Easy competitive programming | 70 | Practical | Python | Entry-level algorithm and implementation problems, checked against stdin/stdout tests |
| Easy to medium competitive programming | 40 | Practical | Python | Core data structures, maths, greedy and graph problems, checked against stdin/stdout tests |
| Python functions | 40 | Practical | Python | Self-contained functions, checked by unit tests |
| Enterprise SQL | 50 | Practical | PostgreSQL | Multi-table business queries across catalogue, finance, HR, logistics and sales, run on a live PostgreSQL 12 database |
| Regex | 20 | Practical | Regex | `re.fullmatch` patterns, checked against strings that must and must not match |
| Execution tracing | 20 | Practical | Python | Predicting a program's exact output |
| Data transformation | 10 | Practical | Python | Turning raw data into structured output, checked by running it |
| Contract debugging | 10 | Practical | Python, TypeScript | Fixing subtle bugs in pagination, bounds, caching, error handling and null handling, checked against the contract |
| Medium competitive programming | 50 | Hard | Python | Intermediate to hard contest problems, checked against the official tests and validators |
| Olympiad competitive programming | 40 | Hard | Python | Olympiad-level problems from contests such as CEOI, BOI and NWERC, checked against the official tests and validators |
| Multi-language olympiad | 10 | Hard | Rust, C++17, Go, TypeScript | Contest problems compiled and run against the full test suites |

**Why recency matters.** A model that has seen a benchmark's questions in training can score well without being able to do the task, and older benchmarks are widely copied into training data. Three of the four parts are 2026 versions, and every coding problem was published between March and November 2026. AA-Omniscience's public questions are a tenth of the full benchmark, and Artificial Analysis reports that scores on them track the private 90% almost exactly (r = 0.991). Basic skills is the oldest part, but it tests skills rather than facts, so remembered answers help little.

**Scoring: every question has equal weight.** On AA-Omniscience a correct answer scores +1, declining 0 and a wrong answer −1, so confident mistakes cost points. Every other question scores 1 if correct and 0 if not. The score is the average over all 1,200 questions, × 100. Only AA-Omniscience uses an AI grader (Artificial Analysis's own prompt); everything else is graded by exact match, letter choice or running the answer: code against tests, SQL against a live database and regular expressions against match sets.

## How to run

**Setup** (needs [uv](https://docs.astral.sh/uv/) and Python 3.10 or later):

```bash
uv sync
export OPENAI_API_KEY=...      # used by the AA-Omniscience grader on every run
export HF_TOKEN=...            # some coding questions are gated: accept their terms on Hugging Face first
uv run fetch_codeforces.py     # downloads the Codeforces statements and tests (about 5 minutes)
```

A full run is 1,200 requests plus 300 grader requests. `--cap` stops at a spend limit (default $50), and running the same command again resumes where it stopped.

### Telluvian Model Select

```bash
export TELLUVIAN_API_KEY=...
uv run run.py --system model-select-100 --provider telluvian --level 100   # or a model: --level claude-opus-5.5
```

Each answer records the model Model Select chose. Its cost is that model's list price on all tokens used, plus the Model Select fee of $0.05 per 1M prompt tokens.

### Other models

```bash
uv run run.py --system gpt-6.2-astra --provider openai    --model gpt-6.2-astra   --price 8 40
uv run run.py --system opus-5.5      --provider anthropic --model claude-opus-5-5 --price 4 20
uv run run.py --system neon          --provider gemini    --model gemini-4-neon   --price 3 15
```

`--price` is the list price in dollars per 1M input and output tokens.

### Other routers

Any router with an OpenAI-compatible endpoint:

```bash
uv run run.py --system my-router --provider chat --model their-model-id \
              --base-url https://example.com/v1/chat/completions --key-env MY_ROUTER_KEY
```

If the router reports its own cost (an `x-router-cost-usd` header or `usage.cost`), that cost is used. Routers that need options take them as JSON and headers, for example Microsoft Foundry in quality mode:

```bash
uv run run.py --system foundry-quality --provider chat --model model-router-1 \
              --base-url https://<resource>.services.ai.azure.com/openai/v1/chat/completions --key-env FOUNDRY_KEY \
              --extra-body '{"routing_config": {"mode": "quality", "session_affinity": {"strategy": "none"}}}' \
              --extra-header 'Foundry-Features: ModelRouterControls=V1Preview'
```

### Grade the coding answers

Grading runs model-written code, so do it on a Linux machine where you are root, ideally a throwaway VM or container, with no API keys on it:

```bash
sudo bash codeforces/setup_sandbox.sh    # pinned Python 3.12 + numpy, and an unprivileged sandbox user
sudo python3 grade_codeforces.py
```

Each program runs as the sandbox user with no network, no subprocesses and no file writes, an empty environment, and CPU, memory and output limits. It counts as correct only if it passes every test within the Python time limit (3 × the original contest's, between 3 and 15 seconds). Grading refuses to start while key files are present.

### Score

```bash
uv run score.py
```

Prints each system's score and cost, and writes `results/my_scores.csv` to compare with `results/published.csv`.

## Notes

- **SelectBench Coding 360 is downloaded, not included.** Some of its questions are licensed in ways that stop us redistributing them here: XYBench is gated and licensed CC BY-NC-SA 3.0, and Codeforces statements belong to Codeforces and their authors. `run.py` downloads XYBench with your Hugging Face token; `fetch_codeforces.py` downloads the statements, one request every 3 seconds, and checks each prompt against the published version.
- **The same output limit for everyone.** Every system gets the same token limit per question, reasoning included: 16,000 on AA-Omniscience and 4,096 everywhere else, SelectBench Coding 360 included.
- **Beyond this benchmark.** Real traffic also has follow-on turns in a conversation, gibberish and malformed prompts, and requests where a warm prompt cache changes the cheapest choice. We test Model Select on these internally; they are not part of SelectBench. If you would like to compare your router with ours on them, contact **[hello@telluvian.ai](mailto:hello@telluvian.ai)**.

## Licences

The code is MIT-licensed (`LICENSE`). The questions keep their sources' licences; see `NOTICE.md`.
