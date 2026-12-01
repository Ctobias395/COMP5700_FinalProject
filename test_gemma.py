from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

model_id = "google/gemma-3-1b-it"

print("Loading Gemma...")

tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    torch_dtype=torch.float32
)

print("Model loaded successfully!")

inputs = tokenizer(
    "Explain Docker security in one sentence.",
    return_tensors="pt"
)

with torch.no_grad():
    outputs = model.generate(
        **inputs,
        max_new_tokens=50
    )

print(tokenizer.decode(
    outputs[0],
    skip_special_tokens=True
))

print("GEMMA TEST COMPLETE")