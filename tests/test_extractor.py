import json
import pymupdf
import torch
from unittest.mock import MagicMock, patch

from extractor import (
    validate_inputs,
    zero_shot_prompt,
    few_shot_prompt,
    chain_of_thought_prompt,
    extract_kdes,
    save_llm_outputs
)


def test_validate_inputs(tmp_path):
    first = tmp_path / "first.pdf"
    second = tmp_path / "second.pdf"

    for path in (first, second):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "Docker security")
        document.save(path)
        document.close()

    results = validate_inputs(first, second)

    assert len(results) == 2
    assert "Docker security" in results[0]


def test_zero_shot_prompt():
    result = zero_shot_prompt("Docker security")

    assert isinstance(result, str)
    assert "Docker security" in result
    assert "JSON" in result


def test_few_shot_prompt():
    result = few_shot_prompt("Docker security")

    assert isinstance(result, str)
    assert "Example" in result
    assert "Docker security" in result


def test_chain_of_thought_prompt():
    result = chain_of_thought_prompt("Docker security")

    assert isinstance(result, str)
    assert "step by step" in result
    assert "Docker security" in result


def test_extract_kdes():
    tokenizer = MagicMock()
    model = MagicMock()

    tokenizer.apply_chat_template.return_value = "prompt"

    inputs = MagicMock()
    inputs.to.return_value = {
        "input_ids": torch.tensor([[1, 2]])
    }

    tokenizer.return_value = inputs

    tokenizer.decode.return_value = json.dumps({
        "Container User": ["4.1"]
    })

    model.generate.return_value = torch.tensor(
        [[1, 2, 3, 4]]
    )

    with patch(
        "extractor.load_model",
        return_value=(tokenizer, model, "cpu")
    ):
        result, logs = extract_kdes(
            "4.1 Use a non-root user (Manual)"
        )

    assert isinstance(result, dict)
    assert len(result) > 0
    assert len(logs) == 3
    assert result["element1"]["name"] == "container user"


def test_save_llm_outputs(tmp_path):
    output = tmp_path / "llm_outputs.txt"

    logs = [{
        "model": "google/gemma-3-1b-it",
        "prompt": "Identify security requirements",
        "type": "zero-shot",
        "output": "Container User"
    }]

    save_llm_outputs(logs, output)

    assert output.exists()

    content = output.read_text(encoding="utf-8")

    assert "*LLM Name*" in content
    assert "*Prompt Used*" in content
    assert "*Prompt Type*" in content
    assert "*LLM Output*" in content