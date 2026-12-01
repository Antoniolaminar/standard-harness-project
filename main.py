import os
import sys
from dotenv import load_dotenv
from openai import OpenAI
import json
from pathlib import Path
import subprocess
import shutil
import fileman_tools
import commandbased_tools

sys.stdout.reconfigure(encoding="utf-8")  #support to emojis
load_dotenv()

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama")
MODEL = "qwen3:1.7b"

BASE_DIR = Path(__file__).resolve().parent #current directory
WORKSPACE = BASE_DIR / "workspace"
TOOL_SCHEMAS = json.loads((BASE_DIR / "tools.json").read_text(encoding="utf-8")) #define what each tool can do
MAX_STEPS = 25



TOOLS = {"list_files": fileman_tools.list_files, 
        "read_file": fileman_tools.read_file, 
        "make_dir": fileman_tools.make_dir, 
        "run_tests": commandbased_tools.run_tests, 
        "run_lint": commandbased_tools.run_lint, 
        "run_build": commandbased_tools.run_build, 
        "git_status": commandbased_tools.git_status, 
        "git_switch": commandbased_tools.git_switch, 
        "git_commit": commandbased_tools.git_commit, 
        "git_setup": commandbased_tools.git_setup}

history = [
    {"role": "system", "content": "You are designed to help with anything asked. Reply in plain text. Never wrap your answer in tags. Before answering anything think about the tools you have and if you need to apply them. /no_think"},
]


def run_tool(call) -> str:
    #run one tool call and return its result as text
    try:
        args = json.loads(call.function.arguments or "{}")
        print(f"  [tool] {call.function.name}({args})") #dev debug message
        return TOOLS[call.function.name](**args)
    except subprocess.TimeoutExpired as e:
        return f"Error: command timed out after {e.timeout} seconds."

def chat(user_message: str) -> str:
    history.append({"role": "user", "content": user_message})

    #agentic loop: keep calling the model until it stops asking for tools
    for _ in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=MODEL, messages=history, tools=TOOL_SCHEMAS
        )
        message = response.choices[0].message
        history.append(message)

        #no tools requested
        if not message.tool_calls:
            return message.content or ""

        #run every tool it asked for and send the results back
        for call in message.tool_calls:
            history.append(
                {"role": "tool", "tool_call_id": call.id, "content": run_tool(call)}
            )

    return "too many steps"

#allow the user to make multiple questions
if __name__ == "__main__":
    print(f"assistant ({MODEL}) - ctrl+c to quit")
    try:
        while True:
            question = input("\nyou: ")
            print("\nassistant:", chat(question))
    except (EOFError, KeyboardInterrupt):
        print("\nbye!")
