import json
import subprocess
from typing import Any

from openai.types.chat import ChatCompletionMessageFunctionToolCall

from standard_harness.config import (
    MAX_STEPS,
    MODEL,
    SYSTEM_PROMPT,
    TOOL_SCHEMAS,
    client,
)
from standard_harness.tools import TOOLS

history: list[Any] = [{"role": "system", "content": SYSTEM_PROMPT}]


def run_tool(call: ChatCompletionMessageFunctionToolCall) -> str:
    # run one tool call and return its result as text
    name = call.function.name
    try:
        args = json.loads(call.function.arguments or "{}")
        print(f"  [tool] {name}({args})")  # dev debug message
        if name not in TOOLS:
            return f"Error: unknown tool '{name}'."
        return TOOLS[name](**args)
    except subprocess.TimeoutExpired as e:
        return f"Error: command timed out after {e.timeout} seconds."
    except (
        Exception
    ) as e:  # bad JSON, wrong args, etc. -> tell the model instead of crashing
        return f"Error running {name}: {e}"


def chat(user_message: str) -> str:
    history.append({"role": "user", "content": user_message})

    # agentic loop: keep calling the model until it stops asking for tools
    for _ in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=MODEL, messages=history, tools=TOOL_SCHEMAS
        )
        message = response.choices[0].message
        history.append(message)

        if not message.tool_calls:
            return message.content or ""

        for call in message.tool_calls:
            if call.type == "function":
                result = run_tool(call)
            else:
                result = "Error: only function tools are supported."
            history.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return "too many steps"
