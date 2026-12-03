import io
import logging
import sys

from standard_harness.agent import chat
from standard_harness.config import MODEL, PROJECT_ROOT


def main() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # support to emojis
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=log_dir / "harness.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    print(f"assistant ({MODEL}) - ctrl+c to quit")
    try:
        while True:
            question = input("\nyou: ")
            print("\nassistant:", chat(question))
    except EOFError, KeyboardInterrupt:
        print("\nbye!")


if __name__ == "__main__":
    main()
