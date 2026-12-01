import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama")

MODEL = "qwen3:1.7b"
MAX_STEPS = 25

BASE_DIR = Path(__file__).resolve().parent #current directory
PACKAGE_DIR = Path(__file__).resolve().parent #src/standard_harness
PROJECT_ROOT = PACKAGE_DIR.parents[1] #standard-harness/
WORKSPACE = PROJECT_ROOT / "workspace"
TOOL_SCHEMAS = json.loads((PACKAGE_DIR / "tools" / "tools.json").read_text(encoding="utf-8")) #define what each tool can do

SYSTEM_PROMPT = (
    "You are designed to help with anything asked. Reply in plain text. Never wrap your answer in tags. Before answering anything think about the tools you have and if you need to apply them. /no_think"
)