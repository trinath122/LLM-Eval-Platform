import json
import os
from dotenv import load_dotenv
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision

load_dotenv()

def run_ragas_eval(benchmark_path: str) -> dict:
    # Load benchmark data
    with open(benchmark_path, "r") as f:
        data = json.load(f)

    # Format for RAGAS
    formatted = {
        "question": [d["question"] for d in data],
        "answer": [d["ground_truth"] for d in data],
        "contexts": [[d["context"]] for d in data],
        "ground_truth": [d["ground_truth"] for d in data],
    }

    dataset = Dataset.from_dict(formatted)

    # Run evaluation
    print("Running RAGAS evaluation...")
    results = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision],
    )

    scores = {
        "faithfulness": round(results["faithfulness"], 3),
        "answer_relevancy": round(results["answer_relevancy"], 3),
        "context_precision": round(results["context_precision"], 3),
    }

    print(f"RAGAS Scores: {scores}")
    return scores


if __name__ == "__main__":
    run_ragas_eval("data/benchmark.json")