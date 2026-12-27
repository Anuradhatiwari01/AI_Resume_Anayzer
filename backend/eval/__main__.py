import argparse
import json
import sys

from eval.score import BASELINE, SPLITS, drops, evaluate, load, table


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m eval",
        description="Measure job and resume reading. Fails if a number is below the baseline.",
    )
    parser.add_argument("--record", action="store_true", help="save these numbers as the baseline")
    record = parser.parse_args().record

    results = {}
    for split in SPLITS:
        results[split], mistakes = evaluate(load(split))
        # Held-out mistakes are never shown, so that nothing is tuned on them.
        if split == "tune":
            print("\n".join(["Mistakes in the tune cases:", *mistakes]), end="\n\n")
    print(table(results))

    if record:
        BASELINE.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("\nBaseline recorded. Copy the table into docs/TESTING_STRATEGY.md.")
        return 0

    if dropped := drops(results, json.loads(BASELINE.read_text(encoding="utf-8"))):
        print("\nBELOW THE BASELINE:", *dropped, sep="\n")
        return 1
    print("\nNothing is below the baseline.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
