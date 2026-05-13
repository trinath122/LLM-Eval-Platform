# LLM-Eval-Platform

Scaffold for running LLM evaluations against a benchmark, with multiple evaluator backends and CI-friendly layout.

## Layout

| Path | Purpose |
|------|---------|
| `data/benchmark.json` | Evaluation dataset |
| `evaluators/` | Evaluator implementations (Ragas, DeepEval, judge-style runs) |
| `reports/` | Generated reports (gitignored) |
| `run_eval.py` | Entry point to run evaluations |
| `config.yaml` | Model, thresholds, benchmark path, and reporting settings |
| `.github/workflows/eval_on_pr.yml` | Optional CI workflow |

## Setup

1. Create a virtual environment and install dependencies (populate `requirements.txt` as you add packages).

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Create a `.env` file for API keys when needed. `.env` is gitignored.

## Configuration

Edit `config.yaml` for model provider, score thresholds, benchmark path, sample size, and report output directory.

## Running

```bash
python run_eval.py
```

Reports are written under `reports/` by default (that directory is not tracked in git).

## License

Add a license if you publish this repository.
