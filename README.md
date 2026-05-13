# LLM-Eval-Platform

A small **Python evaluation harness** for measuring how well answers behave on a fixed **Q&A benchmark**, then deciding whether they pass **quality gates** before you treat a model as “good enough” for a workflow (for example, a RAG pipeline or a customer-facing bot).

This repository is a **working skeleton**: the main path (`run_eval.py` → LLM-as-a-judge) is implemented end-to-end; **RAGAS** exists as an alternate evaluator module; **DeepEval** is reserved for future work. Nothing here is a hosted “platform” by itself—it is code you run locally or in CI, backed by your own API keys and data.

---

## What problem this solves

When you change models, prompts, or retrieval, you need repeatable answers to:

1. **Score** many examples on dimensions that matter (here: **correctness**, **groundedness**, **relevance**).
2. **Compare** runs over time using saved JSON reports.
3. **Block bad releases** by failing the process (non-zero exit) when averages fall below configured **thresholds**.

That is the core loop this repo implements.

---

## How a run works (high level)

```mermaid
flowchart LR
  subgraph inputs
    B[benchmark.json]
    C[config.yaml]
    E[.env secrets]
  end
  subgraph run
    R[run_eval.py]
    J[run_judge_eval.py]
    G[Groq API]
  end
  subgraph outputs
    P[Gate pass / fail]
    F[reports/eval_report_*.json]
  end
  B --> R
  C --> R
  E --> J
  R --> J
  J --> G
  G --> J
  J --> R
  R --> P
  R --> F
```

1. **`run_eval.py`** loads **`config.yaml`**, reads the benchmark path, and calls **`run_judge_eval`**.
2. The judge sends each **question + context + answer** to **Groq** and expects **strict JSON** scores back.
3. **`run_eval.py`** averages the three metrics across all scored items, compares them to **`thresholds`** in config, prints a **Responsible AI Gate Check**, writes a **timestamped report** under **`reports/`**, and **`exit(1)`** if any metric is below its threshold.

---

## Repository layout

| Path | Role |
|------|------|
| **`run_eval.py`** | CLI entrypoint: orchestration, averaging, gate check, report write, process exit code. |
| **`config.yaml`** | Model metadata (informational today), per-metric thresholds, benchmark path, sample size (see note below), report directory name for future use. |
| **`data/benchmark.json`** | List of evaluation examples (see schema below). Can be large; keep out of Git if you replace it with private data. |
| **`evaluators/run_judge_eval.py`** | **LLM-as-a-judge** implementation using **Groq** + `GROQ_API_KEY`. Parses JSON scores; retries on failure. |
| **`evaluators/ragas_eval.py`** | Optional **RAGAS** evaluation (faithfulness, answer relevancy, context precision). Run as a script or import `run_ragas_eval`. |
| **`evaluators/deepeval_eval.py`** | Placeholder for **DeepEval**-style metrics (not wired into `run_eval.py` yet). |
| **`.github/workflows/eval_on_pr.yml`** | Reserved for CI (currently empty—add steps to install deps, set secrets, run `python run_eval.py`). |
| **`reports/`** | Generated **JSON** reports; **gitignored** so local runs do not clutter the repo. |

---

## Benchmark format (`data/benchmark.json`)

The file must be a **JSON array** of objects. Each object is one evaluation row:

| Field | Meaning |
|--------|---------|
| **`question`** | User-style question. |
| **`context`** | Passage or retrieved context (may be truncated inside the judge for token limits). |
| **`ground_truth`** | Reference answer used in the current judge path as the **candidate answer** to score (useful when you are checking how a model judges a known-good answer, or swap this field for your model output when you change the pipeline). |

Example (shortened):

```json
[
  {
    "question": "when is the last episode of season 8 of the walking dead",
    "context": "The Walking Dead ( season 8 ) - Wikipedia ...",
    "ground_truth": "March 18, 2018"
  }
]
```

**Operational note:** Your real `benchmark.json` may contain hundreds of rows. Each Groq call adds latency (and the judge code sleeps briefly between calls), so long benchmarks are slow and cost API usage—start with a **small slice** while iterating.

---

## Configuration (`config.yaml`)

| Section | Purpose |
|---------|---------|
| **`model`** | `provider` and `name` describe which model you intend to use. **`run_judge_eval.py` currently hardcodes the Groq model name** in the API call; align these when you refactor so a single config value drives behavior. |
| **`thresholds`** | Minimum **average** score (0–1 scale from the judge) for **`correctness`**, **`groundedness`**, and **`relevance`**. If any averaged metric is **below** its threshold, gates **fail** and `run_eval.py` exits with code **1**. |
| **`benchmark.path`** | Path to the JSON benchmark file (default `data/benchmark.json`). |
| **`benchmark.sample_size`** | Intended cap on how many rows to evaluate. **`run_eval.py` does not pass this into `run_judge_eval` yet**—the judge function defaults to its own slice limit. Wire this when you want config-driven sample sizes. |
| **`reporting.output_dir`** | Intended directory for reports; **`run_eval.py` currently writes to `reports/`** by name in code. Unify on this setting when you extend reporting. |

---

## Environment variables

Create a **`.env`** file in the project root (it is **gitignored**). At minimum for the default judge path:

| Variable | Required for | Notes |
|----------|----------------|-------|
| **`GROQ_API_KEY`** | Groq judge + any Groq-backed path | From the Groq console. Never commit this file. |

**RAGAS** paths may need additional keys depending on how you configure embeddings and LLM backends inside RAGAS—consult the RAGAS docs for your stack.

---

## Setup

### 1. Python environment

Use **Python 3.10+** (3.11/3.12 are common). Create a virtual environment:

**Windows (cmd):**

```bat
cd /d D:\llm-eval-platform
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
cd /path/to/llm-eval-platform
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Dependencies

`requirements.txt` may be empty in your clone; install what the code imports today, for example:

```bash
pip install pyyaml groq python-dotenv
```

For **RAGAS** (`evaluators/ragas_eval.py`):

```bash
pip install ragas datasets
```

…and any extra packages RAGAS needs for your chosen evaluation LLM/embeddings.

### 3. Secrets

```bash
copy NUL .env
```

Add:

```env
GROQ_API_KEY=your_key_here
```

---

## Running evaluations

### Main path (gates + report)

From the repo root:

```bash
python run_eval.py
```

**Success:** prints average scores, shows **PASS** for each threshold, writes `reports/eval_report_<timestamp>.json`, exits **0**.  
**Failure:** any average below threshold → prints **FAIL**, still saves the report, exits **1** (useful in CI to block merges).

### Judge-only (debug)

```bash
python -m evaluators.run_judge_eval
```

Uses the module’s default path unless you edit the `__main__` block.

### RAGAS (alternate metrics)

```bash
python -m evaluators.ragas_eval
```

Returns aggregate scores (faithfulness, answer relevancy, context precision). Integrate into `run_eval.py` if you want one command to run both judge and RAGAS.

---

## Reports (`reports/`)

Each run produces JSON similar to:

- **`timestamp`** — run id string.  
- **`gates_passed`** — boolean summary.  
- **`judge_results`** — list of per-question objects (scores + question text + reasoning from the judge).

Because **`reports/`** is gitignored, treat reports as **local or CI artifacts**; upload them elsewhere if you need a history dashboard.

---

## Continuous integration (next step)

`.github/workflows/eval_on_pr.yml` is a placeholder. A typical workflow would:

1. Check out the repo.  
2. Set up Python.  
3. Install dependencies.  
4. Inject **`GROQ_API_KEY`** from **GitHub Actions secrets**.  
5. Run **`python run_eval.py`** and let exit code **1** fail the job.

Keep benchmarks and keys out of public logs.

---

## Extending this project

| Idea | Where to start |
|------|----------------|
| **Wire `sample_size` from config** | Pass `config["benchmark"]["sample_size"]` into `run_judge_eval`. |
| **Single source of truth for model name** | Read `config["model"]` in `run_judge_eval` instead of hardcoding `llama-3.1-8b-instant`. |
| **Score real model outputs** | Replace or add a field for **model answer** in the benchmark and change the judge prompt to compare context vs model answer vs ground truth. |
| **DeepEval** | Implement `evaluators/deepeval_eval.py` and call it from `run_eval.py` behind a flag or config section. |
| **RAGAS in the main gate** | Merge RAGAS metrics into `check_gates` or define separate thresholds in YAML. |

---

## Troubleshooting

| Symptom | Likely cause |
|---------|----------------|
| **`GROQ_API_KEY` errors** | Missing or wrong `.env`, or not running from project root so `load_dotenv()` does not find the file. |
| **JSON parse errors from judge** | Model returned non-JSON or extra text; tighten the prompt or add a JSON repair step. |
| **Very slow runs** | Large benchmark × API latency × intentional delay between calls in the judge loop. |
| **`git push` / SSH issues** | See GitHub’s SSH key docs; ensure `origin` points at your repository. |

---

## License

Add a `LICENSE` file when you decide how this code may be reused.
