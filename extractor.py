import re
import json
from pathlib import Path
from functools import lru_cache

import pymupdf as fitz
import yaml
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL_NAME = "google/gemma-3-1b-it"


# Function 1: Validate and read PDF inputs
def validate_inputs(file1, file2):
    documents = []

    for filename in (file1, file2):
        path = Path(filename)

        if not path.is_file():
            raise FileNotFoundError(filename)

        if path.suffix.lower() != ".pdf":
            raise ValueError("Input must be a PDF file.")

        with fitz.open(path) as pdf:
            if pdf.needs_pass:
                raise ValueError("PDF is password protected.")

            text = "\n".join(page.get_text() for page in pdf)

        if not text.strip():
            raise ValueError("PDF contains no readable text.")

        documents.append(text)

    return documents


# Function 2: Zero-shot prompt
def zero_shot_prompt(text):
    return (
        "Identify key data elements and their security "
        "requirements from the following Docker recommendations. "
        "Group related requirements under consistent element names. "
        "Return only a JSON object mapping element names "
        "to lists of recommendation IDs. "
        "Do not invent recommendation IDs.\n\n"
        + text
    )


# Function 3: Few-shot prompt
def few_shot_prompt(text):
    return (
        "Group Docker security recommendations by key data element. "
        "Return only JSON mapping element names to lists of IDs.\n"
        'Example input: 4.1 Use a non-root container user.\n'
        'Example output: {"Container User": ["4.1"]}\n'
        'Example input: 5.11 Limit container memory.\n'
        'Example output: {"Resource Limits": ["5.11"]}\n'
        "Use consistent names and do not invent IDs.\n\n"
        + text
    )


# Function 4: Chain-of-thought prompt
def chain_of_thought_prompt(text):
    return (
        "Analyze these Docker security recommendations step by step. "
        "First identify the configuration object involved. "
        "Next identify its security requirement. "
        "Then group related recommendations under consistent "
        "key data element names. "
        "Return only the final JSON object mapping element "
        "names to lists of recommendation IDs. "
        "Do not invent IDs.\n\n"
        + text
    )


@lru_cache(maxsize=1)
def load_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    device = "cuda" if torch.cuda.is_available() else "cpu"

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=(
            torch.float16 if device == "cuda"
            else torch.float32
        )
    ).to(device)

    model.eval()
    return tokenizer, model, device


def extract_recommendations(text):
    pattern = (
        r"(?m)^[ \t]*(\d+(?:\.\d+){1,2})[ \t]+"
        r"([^\n]+(?:\n(?![ \t]*\d)[^\n]+){0,3}?)"
        r"\s*\((?:Manual|Automated)\)"
    )

    recommendations = {}

    for req_id, title in re.findall(pattern, text):
        title = " ".join(title.split())
        recommendations[req_id] = title

    if not recommendations:
        raise ValueError("No recommendations were detected.")

    return recommendations


# Function 5: Extract KDEs using Gemma
def extract_kdes(text):
    tokenizer, model, device = load_model()

    recommendations = extract_recommendations(text)

    entries = list(recommendations.items())
    groups = {}
    logs = []

    prompt_functions = {
        "zero-shot": zero_shot_prompt,
        "few-shot": few_shot_prompt,
        "chain-of-thought": chain_of_thought_prompt
    }

    batch_size = 20

    for start in range(0, len(entries), batch_size):
        batch = dict(entries[start:start + batch_size])

        batch_text = "\n".join(
            f"{key}: {value}"
            for key, value in batch.items()
        )

        for prompt_type, prompt_function in prompt_functions.items():
            prompt = prompt_function(batch_text)

            print(
                f"Processing batch {start // batch_size + 1}: "
                f"{prompt_type}",
                flush=True
            )

            formatted = tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt}],
                tokenize=False,
                add_generation_prompt=True
            )

            inputs = tokenizer(
                formatted,
                return_tensors="pt"
            ).to(device)

            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=350,
                    do_sample=False
                )

            generated = outputs[0][inputs["input_ids"].shape[1]:]

            response = tokenizer.decode(
                generated,
                skip_special_tokens=True
            )

            logs.append({
                "model": MODEL_NAME,
                "prompt": prompt,
                "type": prompt_type,
                "output": response
            })

            try:
                match = re.search(r"\{.*\}", response, re.S)

                if not match:
                    continue

                parsed = json.loads(match.group())

                for name, ids in parsed.items():
                    if not isinstance(ids, list):
                        continue

                    name = " ".join(str(name).lower().split())

                    for req_id in ids:
                        req_id = str(req_id)

                        if req_id in batch:
                            groups.setdefault(name, set()).add(
                                req_id
                            )

            except (ValueError, AttributeError):
                continue

    if not groups:
        raise RuntimeError("Gemma returned no valid KDE groups.")

    covered = set().union(*groups.values())

    missing = set(recommendations) - covered

    if missing:
        groups["unclassified requirements"] = missing

    result = {}

    for index, (name, ids) in enumerate(
        sorted(groups.items()), start=1
    ):
        result[f"element{index}"] = {
            "name": name,
            "requirements": [
                f"{req_id} {recommendations[req_id]}"
                for req_id in sorted(ids)
            ]
        }

    return result, logs


# Function 6: Save LLM outputs
def save_llm_outputs(logs, output_file):
    with open(output_file, "w", encoding="utf-8") as file:
        for log in logs:
            file.write(
                f"*LLM Name*\n{log['model']}\n\n"
                f"*Prompt Used*\n{log['prompt']}\n\n"
                f"*Prompt Type*\n{log['type']}\n\n"
                f"*LLM Output*\n{log['output']}\n\n"
                + "=" * 60 + "\n\n"
            )


def save_yaml(data, output_file):
    with open(output_file, "w", encoding="utf-8") as file:
        yaml.safe_dump(
            data,
            file,
            sort_keys=False,
            allow_unicode=True
        )


def run_extractor(file1, file2, output_dir="outputs"):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    documents = validate_inputs(file1, file2)
    yaml_files = []
    all_logs = []
    cache = {}

    for filename, text in zip((file1, file2), documents):
        stem = Path(filename).stem

        print(f"\nProcessing {filename}", flush=True)

        if text not in cache:
            cache[text] = extract_kdes(text)

        data, logs = cache[text]

        yaml_path = output_dir / f"{stem}-kdes.yaml"

        save_yaml(data, yaml_path)

        yaml_files.append(yaml_path)
        all_logs.extend(logs)

        print(f"Saved {yaml_path}")

    save_llm_outputs(
        all_logs,
        output_dir / "llm_outputs.txt"
    )

    return yaml_files


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        print("Usage: python extractor.py first.pdf second.pdf")
        sys.exit(1)

    run_extractor(sys.argv[1], sys.argv[2])