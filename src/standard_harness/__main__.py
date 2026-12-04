import io
import logging
import sys

from standard_harness.agent import chat
from standard_harness.config import MODEL, PROJECT_ROOT


def main() -> None:
    # entry point of the harness: `uv run standard-harness`

    # print in utf-8 (accents and emojis), the windows terminal default is not
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")

    # every tool call is written to logs/harness.log (folder created if missing)
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=log_dir / "harness.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",  # date, level, message
    )

    print(f"assistant ({MODEL}) - ctrl+c to quit")
    try:
        # chat loop: read a request, let the agent work with the tools
        while True:
            question = input("\nyou: ")
            print("\nassistant:", chat(question))
    except EOFError, KeyboardInterrupt:
        print("\nbye!")


if __name__ == "__main__":
    main()
