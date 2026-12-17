import sys

from .cli import main


def principal() -> None:
    sys.exit(main())


if __name__ == "__main__":
    principal()
