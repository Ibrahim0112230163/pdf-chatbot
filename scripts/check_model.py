"""Check credentials and one grounded request without ever displaying the key."""
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.engine import Engine
from app.llm import ModelError

ROOT = Path(__file__).resolve().parents[1]


async def main():
    load_dotenv(ROOT / ".env")
    if os.getenv("ANSWER_MODE")!="openai" or not os.getenv("LLM_MODEL"):
        print("Model is not configured. Run scripts/configure_groq.ps1 or edit local .env.")
        return 1
    print("Testing configured model:",os.environ["LLM_MODEL"])
    try:
        answer = await Engine(ROOT / "data/index").ask("What is supervised learning?")
    except (ModelError,OSError,ValueError) as exc:
        print("Check failed:",str(exc))
        return 1
    print(answer.model_dump_json(indent=2))
    return 0 if answer.sources else 1


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(asyncio.run(main()))
