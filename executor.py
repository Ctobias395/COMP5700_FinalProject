from pathlib import Path
import subprocess
import json
import zipfile
import tempfile
import pandas as pd

NO_NAMES = "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
NO_REQUIREMENTS = "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"

RULE_MAPPING = {
    "non-root": ["DL3002"],
    "container user": ["DL3002"],
    "root user": ["DL3002"],
    "base image": ["DL3006", "DL3007"],
    "trusted registry": ["DL3026"],
    "unnecessary packages": ["DL3015"],
    "healthcheck": ["DL3012"],
    "update instructions": ["DL3009"],
    "apt-get": ["DL3008", "DL3009"],
    "copy is used instead of add": ["DL3020"],
    "copy instead of add": ["DL3020"],
    "privileged ports": ["DL3011"],
    "package version": ["DL3008", "DL3018", "DL3013"]
}

COLUMNS = [
    "FilePath",
    "DefaultSeverity",
    "RULEID",
    "COUNT"
]


# Function 1: Load difference files
def load_difference_files(file1, file2):
    results = []

    for filename in (file1, file2):
        path = Path(filename)

        if not path.is_file():
            raise FileNotFoundError(filename)

        if path.suffix.lower() != ".txt":
            raise ValueError("Input must be a TXT file.")

        results.append(
            path.read_text(encoding="utf-8").strip()
        )

    return results[0], results[1]


# Function 2: Map differences to Hadolint rules
def map_hadolint_rules(names, requirements, output_file):
    if names == NO_NAMES and requirements == NO_REQUIREMENTS:
        result = "NO DIFFERENCES FOUND"

    else:
        combined = (names + "\n" + requirements).lower()
        matched = set()

        for keyword, rules in RULE_MAPPING.items():
            if keyword in combined:
                matched.update(rules)

        if matched:
            result = "\n".join(sorted(matched))
        else:
            result = "NO MAPPING FOUND"

    Path(output_file).write_text(
        result + "\n",
        encoding="utf-8"
    )

    return result


# Function 3: Execute Hadolint
def execute_hadolint(dataset, rules_file):
    dataset = Path(dataset)

    if not dataset.exists():
        raise FileNotFoundError(dataset)

    rules = Path(rules_file).read_text(
        encoding="utf-8"
    ).strip()

    scan_all = rules in (
        "NO DIFFERENCES FOUND",
        "NO MAPPING FOUND"
    )

    selected_rules = set(rules.splitlines())
    records = []

    with tempfile.TemporaryDirectory() as temp:
        if dataset.is_file():
            with zipfile.ZipFile(dataset) as archive:
                archive.extractall(temp)

            folder = Path(temp)

        else:
            folder = dataset

        files = [
            path for path in folder.rglob("*")
            if path.is_file()
            and (
                "dockerfile" in path.name.lower()
                or path.suffix.lower() == ".dockerfile"
            )
        ]

        if not files:
            raise ValueError("No Dockerfiles found.")

        for path in files:
            print(f"Scanning {path.name}", flush=True)

            command = [
                "docker", "run", "--rm", "-i",
                "hadolint/hadolint",
                "hadolint", "--format", "json", "-"
            ]

            result = subprocess.run(
                command,
                input=path.read_bytes(),
                capture_output=True
            )

            try:
                findings = json.loads(result.stdout)
            except (ValueError, UnicodeError) as error:
                raise RuntimeError(
                    result.stderr.decode(errors="replace")
                ) from error

            for finding in findings:
                rule = finding["code"]

                if scan_all or rule in selected_rules:
                    records.append({
                        "FilePath": str(
                            path.relative_to(folder)
                        ),
                        "DefaultSeverity": finding["level"],
                        "RULEID": rule,
                        "COUNT": 1
                    })

    dataframe = pd.DataFrame(
        records,
        columns=COLUMNS
    )

    if not dataframe.empty:
        dataframe = dataframe.groupby(
            ["FilePath", "DefaultSeverity", "RULEID"],
            as_index=False
        )["COUNT"].sum()

    return dataframe


# Function 4: Generate CSV
def generate_csv(dataframe, output_file):
    dataframe = dataframe.reindex(columns=COLUMNS)

    dataframe.to_csv(
        output_file,
        index=False
    )

    return Path(output_file)


def run_executor(
    names_file,
    requirements_file,
    dataset,
    output_dir="outputs"
):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    names, requirements = load_difference_files(
        names_file,
        requirements_file
    )

    rules_file = output_dir / "hadolint_rules.txt"

    map_hadolint_rules(
        names,
        requirements,
        rules_file
    )

    dataframe = execute_hadolint(
        dataset,
        rules_file
    )

    csv_file = generate_csv(
        dataframe,
        output_dir / "hadolint_results.csv"
    )

    print("HADOLINT SCAN COMPLETE")
    print(f"Results saved to: {csv_file}")

    return csv_file


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 4:
        print(
            "Usage: python executor.py "
            "names.txt requirements.txt dataset.zip"
        )
        sys.exit(1)

    run_executor(
        sys.argv[1],
        sys.argv[2],
        sys.argv[3]
    )