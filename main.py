"""Entry for the make.fun bounty "One Image: The Cat Who Definitely Didn't Touch the Sofa"."""

import os

OUTPUT_DIR = os.environ.get("ENTRY_OUTPUT_DIR", "/output")


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, "entry.txt"), "w", encoding="utf-8") as f:
        f.write("placeholder entry - rewritten by the agent\n")


if __name__ == "__main__":
    main()
