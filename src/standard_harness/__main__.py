import io
import sys

from standard_harness.agent import chat
from standard_harness.config import MODEL


def main() -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # support to emojis
    print(f"assistant ({MODEL}) - ctrl+c to quit")
    try:
        while True:
            question = input("\nyou: ")
            print("\nassistant:", chat(question))
    except EOFError, KeyboardInterrupt:
        print("\nbye!")


if __name__ == "__main__":
    main()
