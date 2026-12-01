import argparse
from pathlib import Path

from extractor import run_extractor
from comparator import run_comparator
from executor import run_executor


def main():
    parser = argparse.ArgumentParser(
        description="Docker CIS Security Requirement Analyzer"
    )

    parser.add_argument("pdf1")
    parser.add_argument("pdf2")
    parser.add_argument("dataset", nargs="?", default="dockerfiles.zip")
    parser.add_argument("--output", default="outputs")

    args = parser.parse_args()

    print("TASK 1: EXTRACTOR", flush=True)

    yaml1, yaml2 = run_extractor(
        args.pdf1,
        args.pdf2,
        args.output
    )

    print("TASK 2: COMPARATOR", flush=True)

    names, requirements = run_comparator(
        yaml1,
        yaml2,
        args.output
    )

    print("TASK 3: EXECUTOR", flush=True)

    if Path(args.dataset).exists():
        run_executor(
            names,
            requirements,
            args.dataset,
            args.output
        )

        print("ALL TASKS COMPLETED")

    else:
        print("Tasks 1 and 2 completed.")
        print("Task 3 skipped: Dockerfile dataset missing.")


if __name__ == "__main__":
    main()