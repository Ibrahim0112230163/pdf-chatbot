"""Reproducible evidence checks, NOT a substitute for human answer scoring."""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


async def evaluate(output: Path):
    engine = Engine(ROOT / "data/index")
    cases = json.loads((ROOT / "tests/questions.json").read_text(encoding="utf-8"))
    results = []
    for case in cases:
        response = await engine.ask(case["question"])
        if case.get("unknown"):
            passed = "don't know" in response.answer.lower() and not response.sources
        else:
            passed = all(term.lower() in response.answer.lower() for term in case["contains"])
            passed = passed and any(s.page == case["page"] and (not case.get("label") or s.label == case["label"]) for s in response.sources)
        results.append(dict(**case,passed=passed,response=response.model_dump()))
    report = dict(mode=os.getenv("ANSWER_MODE","preview"),metric="expected evidence/numeric output and citation coverage; not LLM answer accuracy",
                  passed=sum(r["passed"] for r in results),total=len(results),results=results)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"{report['passed']}/{report['total']} evidence checks passed ({report['mode']})")
    for r in results:
        if not r["passed"]:
            print(f"FAIL {r['id']}: {r['question']}\n  {r['response']['answer'][:180]}")
    return report


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT / "artifacts/evaluation.json")
    args = parser.parse_args()
    asyncio.run(evaluate(args.output))

