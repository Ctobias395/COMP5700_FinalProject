from pathlib import Path
import yaml

NO_NAMES = "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
NO_REQUIREMENTS = "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"


# Function 1: Load and validate YAML files
def load_yaml_files(file1, file2):
    documents = []

    for filename in (file1, file2):
        path = Path(filename)

        if not path.is_file():
            raise FileNotFoundError(filename)

        if path.suffix.lower() not in (".yaml", ".yml"):
            raise ValueError("Input must be a YAML file.")

        with open(path, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid YAML structure.")

        elements = {}

        for element in data.values():
            if not isinstance(element, dict):
                raise ValueError("Invalid element structure.")

            name = element.get("name")
            requirements = element.get("requirements")

            if not isinstance(name, str):
                raise ValueError("Invalid element name.")

            if not isinstance(requirements, list):
                raise ValueError("Invalid requirements.")

            if not all(isinstance(r, str) for r in requirements):
                raise ValueError("Requirements must be strings.")

            elements.setdefault(name, set()).update(requirements)

        documents.append(elements)

    return documents[0], documents[1]


# Function 2: Compare element names
def compare_element_names(data1, data2, output_file):
    names1 = set(data1)
    names2 = set(data2)

    removed = sorted(names1 - names2)
    added = sorted(names2 - names1)

    results = []

    for name in removed:
        results.append(f"REMOVED: {name}")

    for name in added:
        results.append(f"ADDED: {name}")

    if not results:
        results.append(NO_NAMES)

    Path(output_file).write_text(
        "\n".join(results) + "\n",
        encoding="utf-8"
    )

    return results


# Function 3: Compare element requirements
def compare_element_requirements(data1, data2, output_file):
    results = []

    all_names = set(data1) | set(data2)

    for name in sorted(all_names):
        requirements1 = data1.get(name, set())
        requirements2 = data2.get(name, set())

        removed = sorted(requirements1 - requirements2)
        added = sorted(requirements2 - requirements1)

        for requirement in removed:
            results.append(
                f"{name},REMOVED: {requirement}"
            )

        for requirement in added:
            results.append(
                f"{name},ADDED: {requirement}"
            )

    if not results:
        results.append(NO_REQUIREMENTS)

    Path(output_file).write_text(
        "\n".join(results) + "\n",
        encoding="utf-8"
    )

    return results


def run_comparator(file1, file2, output_dir="outputs"):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data1, data2 = load_yaml_files(file1, file2)

    names_file = output_dir / "element_differences.txt"
    requirements_file = output_dir / "requirement_differences.txt"

    compare_element_names(data1, data2, names_file)

    compare_element_requirements(
        data1,
        data2,
        requirements_file
    )

    print("COMPARISON COMPLETE")
    print(f"Saved: {names_file}")
    print(f"Saved: {requirements_file}")

    return names_file, requirements_file


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        print("Usage: python comparator.py first.yaml second.yaml")
        sys.exit(1)

    run_comparator(sys.argv[1], sys.argv[2])