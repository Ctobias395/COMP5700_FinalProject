import yaml

from comparator import (
    load_yaml_files,
    compare_element_names,
    compare_element_requirements
)


def test_load_yaml_files(tmp_path):
    data = {
        "element1": {
            "name": "container user",
            "requirements": ["Use a non-root user"]
        }
    }

    file1 = tmp_path / "first.yaml"
    file2 = tmp_path / "second.yaml"

    file1.write_text(yaml.safe_dump(data))
    file2.write_text(yaml.safe_dump(data))

    first, second = load_yaml_files(file1, file2)

    assert first == second
    assert "container user" in first


def test_compare_element_names(tmp_path):
    first = {"container user": {"Requirement 1"}}
    second = {"logging": {"Requirement 2"}}

    output = tmp_path / "names.txt"

    results = compare_element_names(first, second, output)

    assert "REMOVED: container user" in results
    assert "ADDED: logging" in results
    assert output.exists()


def test_compare_element_requirements(tmp_path):
    first = {"logging": {"Requirement 1"}}
    second = {"logging": {"Requirement 2"}}

    output = tmp_path / "requirements.txt"

    results = compare_element_requirements(
        first, second, output
    )

    assert "logging,REMOVED: Requirement 1" in results
    assert "logging,ADDED: Requirement 2" in results
    assert output.exists()