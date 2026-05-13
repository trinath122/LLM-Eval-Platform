import json
import os
from datasets import load_dataset
from dotenv import load_dotenv

load_dotenv()

def build_benchmark(output_path: str = "data/benchmark.json", sample_size: int = 500):
    print("Loading Natural Questions dataset from HuggingFace...")
    
    dataset = load_dataset(
        "google-research-datasets/natural_questions",
        "default",
        split="train",
        streaming=True,
        trust_remote_code=True
    )

    benchmark = []
    count = 0

    print(f"Building {sample_size}-query benchmark...")

    for item in dataset:
        if count >= sample_size:
            break

        # Extract question
        question = item["question"]["text"]

        # Extract context from first document token
        context_tokens = item["document"]["tokens"]["token"]
        # Filter out HTML tags
        clean_tokens = [t for t in context_tokens if not t.startswith("<")]
        context = " ".join(clean_tokens)  # first 200 tokens as context

        # Extract short answer if exists
        annotations = item["annotations"]["short_answers"]
        if not annotations or len(annotations[0]["text"]) == 0:
            continue  # skip if no short answer

        ground_truth = annotations[0]["text"][0]

        benchmark.append({
            "question": question,
            "context": context,
            "ground_truth": ground_truth
        })

        count += 1
        if count % 50 == 0:
            print(f"Collected {count} questions...")

    with open(output_path, "w") as f:
        json.dump(benchmark, f, indent=2)

    print(f"\nDone. {count} questions saved to {output_path}")


if __name__ == "__main__":
    build_benchmark()