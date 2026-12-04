import json
import logging
import subprocess
import time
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

log = logging.getLogger("standard_harness")

history: list[Any] = [{"role": "system", "content": SYSTEM_PROMPT}]


def run_tool(call: ChatCompletionMessageFunctionToolCall) -> str:
    # run one tool call and return its result as text
    name = call.function.name

    # the tool must exist
    if name not in TOOLS:
        log.error("unknown tool=%s", name)
        return f"Error: unknown tool '{name}'."

    # the arguments must be valid JSON
    try:
        args = json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError as e:
        log.error("tool=%s invalid arguments: %s", name, e)
        return f"Error: invalid arguments for {name}: {e}"

    print(f"  [tool] {name}({args})")  # dev debug message

    # run the tool and count the time for the logs
    start = time.perf_counter()
    try:
        result = TOOLS[name](**args)
    except subprocess.TimeoutExpired as e:
        log.error("tool=%s timed out after %s seconds", name, e.timeout)
        return f"Error: command timed out after {e.timeout} seconds."
    except Exception as e:  # catch tool errors
        log.error("tool=%s args=%s failed: %s", name, args, e)
        return f"Error running {name}: {e}"

    log.info(
        "tool=%s args=%s result_chars=%d seconds=%.2f",
        name,
        args,
        len(str(result)),
        time.perf_counter() - start,
    )  # log structure
    return result


def chat(user_message: str) -> str:
    # chat with the LLM
    history.append({"role": "user", "content": user_message})

    # agentic loop: keep calling the model until it stops asking for tools
    for _ in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=MODEL, messages=history, tools=TOOL_SCHEMAS
        )
        message = response.choices[0].message
        history.append(message)  # append to history all tools used

        if not message.tool_calls:
            return message.content or ""

        for call in message.tool_calls:
            if call.type == "function":
                result = run_tool(call)
            else:
                result = "Error: only function tools are supported."
            # append to history the result
            history.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return "too many steps"
