import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
API_KEY = os.getenv("LLM_API_KEY", "ollama")
MODEL = os.getenv("LLM_MODEL", "qwen3:1.7b")

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)
MAX_STEPS = 25

BASE_DIR = Path(__file__).resolve().parent  # current directory
PACKAGE_DIR = Path(__file__).resolve().parent  # src/standard_harness
PROJECT_ROOT = PACKAGE_DIR.parents[1]  # standard-harness/
WORKSPACE = PROJECT_ROOT / "workspace"
TOOL_SCHEMAS = json.loads(
    (PACKAGE_DIR / "tools" / "tools.json").read_text(encoding="utf-8")
)  # define what each tool can do
NEEDS_APPROVAL = {"delete_file"}

SYSTEM_PROMPT = (
    "You are designed to help with anything asked. "
    "Reply in plain text. Never wrap your answer in tags. "
    "Before answering anything think about the tools you "
    "have and if you need to apply them. /no_think"
)
