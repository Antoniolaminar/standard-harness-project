import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
API_KEY = os.getenv("LLM_API_KEY", "ollama")
MODEL = os.getenv("LLM_MODEL", "qwen3:1.7b")

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)  # initialize the AI as a variable
MAX_STEPS = 35  # max steps the llm can use before forced to stop

PACKAGE_DIR = Path(__file__).resolve().parent  # standard-harness/src/standard-harness/
PROJECT_ROOT = PACKAGE_DIR.parents[1]  # standard-harness/
WORKSPACE = PROJECT_ROOT / "workspace"  # standard-harness/workspace/
TOOL_SCHEMAS = json.loads(
    (PACKAGE_DIR / "tools" / "tools.json").read_text(encoding="utf-8")
)  # define what each tool can do


SYSTEM_PROMPT = (
    "You are designed to help with anything asked. "
    "Reply in plain text. Never wrap your answer in tags. "
    "Before answering anything think about the tools you "
    "have and if you need to apply them. "
    "if manipulating a project and make sense, "
    "use the src and test file create the project"
    "whenever you are asked to add a function, "
    "edit code or anything in the same sense, "
    "use your tools instead of explaining how to do it, "
    "if its an edit problem never create a new project "
    "if a new function that needs testing is "
    "added try to find a test file to complement"
)  # context prompt
