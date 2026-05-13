import json
import os
import yaml
from datetime import datetime
from evaluators.run_judge_eval import run_judge_eval

load_dotenv_path = os.path.join(os.path.dirname(__file__), ".env")

def load_config():
    with open("config.yaml", "r") as f:
        return yaml.safe_load(f)

def check_gates(scores: dict, thresholds: dict) -> bool:
    passed = True
    print("\n--- Responsible AI Gate Check ---")
    for metric, threshold in thresholds.items():
        score = scores.get(metric)
        if score is None:
            continue
        status = "✅ PASS" if score >= threshold else "❌ FAIL"
        print(f"{metric}: {score} (threshold: {threshold}) → {status}")
        if score < threshold:
            passed = False
    return passed

def save_report(judge_results: list, gates_passed: bool):
    os.makedirs("reports", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        "timestamp": timestamp,
        "gates_passed": gates_passed,
        "judge_results": judge_results,
    }
    path = f"reports/eval_report_{timestamp}.json"
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nReport saved to {path}")

def main():
    config = load_config()
    benchmark_path = config["benchmark"]["path"]

    # Run LLM-as-a-Judge
    judge_results = run_judge_eval(benchmark_path)

    # Average judge scores
    avg_scores = {
        "correctness": round(sum(r["correctness"] for r in judge_results) / len(judge_results), 3),
        "groundedness": round(sum(r["groundedness"] for r in judge_results) / len(judge_results), 3),
        "relevance": round(sum(r["relevance"] for r in judge_results) / len(judge_results), 3),
    }
    print(f"\nAverage Judge Scores: {avg_scores}")

    # Gate check
    gates_passed = check_gates(avg_scores, config["thresholds"])

    # Save report
    save_report(judge_results, gates_passed)

    if not gates_passed:
        print("\n❌ Eval gates failed — model not ready for production")
        exit(1)
    else:
        print("\n✅ All gates passed — model is production ready")

if __name__ == "__main__":
    main()