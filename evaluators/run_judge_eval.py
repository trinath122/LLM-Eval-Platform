import json
import os
import time
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def judge_answer(question: str, context: str, answer: str) -> dict:
    context_trimmed = context[:300]

    prompt = f"""Score this QA pair. Reply ONLY in JSON.

Question: {question}
Context: {context_trimmed}
Answer: {answer}

{{"correctness": 0.0, "groundedness": 0.0, "relevance": 0.0, "reasoning": "one sentence"}}"""

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
            )
            raw = response.choices[0].message.content
            result = json.loads(raw)
            return result
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}")
            time.sleep(5)

    return {"correctness": 0.0, "groundedness": 0.0, "relevance": 0.0, "reasoning": "failed"}


def run_judge_eval(benchmark_path: str, sample_size: int = 100) -> list:
    with open(benchmark_path, "r") as f:
        data = json.load(f)

    data = data[:sample_size]
    results = []
    print(f"Running LLM-as-a-Judge on {len(data)} questions...")

    for i, item in enumerate(data):
        score = judge_answer(
            question=item["question"],
            context=item["context"],
            answer=item["ground_truth"],
        )
        score["question"] = item["question"]
        results.append(score)
        print(f"[{i+1}/{len(data)}] Q: {item['question'][:50]}... → {score}")
        time.sleep(1)  # 1 second delay between calls

    return results


if __name__ == "__main__":
    run_judge_eval("data/benchmark.json")