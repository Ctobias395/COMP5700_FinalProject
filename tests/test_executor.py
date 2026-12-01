import json
import pandas as pd
from unittest.mock import patch

from executor import (
    load_difference_files,
    map_hadolint_rules,
    execute_hadolint,
    generate_csv
)


def test_load_difference_files(tmp_path):
    first = tmp_path / "names.txt"
    second = tmp_path / "requirements.txt"

    first.write_text("ADDED: container user")
    second.write_text("container user,Use non-root user")

    names, requirements = load_difference_files(
        first, second
    )

    assert "container user" in names
    assert "non-root" in requirements


def test_map_hadolint_rules(tmp_path):
    output = tmp_path / "rules.txt"

    result = map_hadolint_rules(
        "ADDED: container user",
        "Use non-root user",
        output
    )

    assert "DL3002" in result
    assert output.exists()


def test_execute_hadolint(tmp_path):
    dataset = tmp_path / "dockerfiles"
    dataset.mkdir()

    dockerfile = dataset / "Dockerfile"
    dockerfile.write_text("FROM ubuntu:latest\n")

    rules = tmp_path / "rules.txt"
    rules.write_text("NO DIFFERENCES FOUND")

    findings = [
        {
            "code": "DL3007",
            "level": "warning",
            "line": 1,
            "message": "Avoid using latest tag"
        }
    ]

    with patch("executor.subprocess.run") as mock_run:
        mock_run.return_value.stdout = (
            json.dumps(findings).encode()
        )
        mock_run.return_value.stderr = b""

        result = execute_hadolint(dataset, rules)

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 1
    assert result.iloc[0]["RULEID"] == "DL3007"
    assert result.iloc[0]["COUNT"] == 1


def test_generate_csv(tmp_path):
    dataframe = pd.DataFrame([
        {
            "FilePath": "Dockerfile",
            "DefaultSeverity": "warning",
            "RULEID": "DL3007",
            "COUNT": 1
        }
    ])

    output = tmp_path / "results.csv"

    generate_csv(dataframe, output)

    assert output.exists()

    result = pd.read_csv(output)

    assert len(result) == 1
    assert result.iloc[0]["RULEID"] == "DL3007"