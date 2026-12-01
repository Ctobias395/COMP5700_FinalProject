# zero-shot

Identify key data elements and their security requirements from the following Docker recommendations. Group related requirements under consistent element names. Return only a JSON object mapping element names to lists of recommendation IDs. Do not invent recommendation IDs.

[DOCUMENT CONTENT]

# few-shot

Group Docker security recommendations by key data element. Return only JSON mapping element names to lists of IDs.
Example input: 4.1 Use a non-root container user.
Example output: {"Container User": ["4.1"]}
Example input: 5.11 Limit container memory.
Example output: {"Resource Limits": ["5.11"]}
Use consistent names and do not invent IDs.

[DOCUMENT CONTENT]

# chain-of-thought

Analyze these Docker security recommendations step by step. First identify the configuration object involved. Next identify its security requirement. Then group related recommendations under consistent key data element names. Return only the final JSON object mapping element names to lists of recommendation IDs. Do not invent IDs.

[DOCUMENT CONTENT]