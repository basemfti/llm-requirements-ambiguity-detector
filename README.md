# Requirements Ambiguity Detector

This project uses Gemini to analyze software requirements for ambiguity and uncertainty. It returns a structured assessment with the ambiguity categories, trigger phrases, severity, explanation, and—when needed—a clearer rewrite.

## Labs

### Lab 1.5: Zero-shot and few-shot comparison

[`llab1.5.py`](./llab1.5.py) analyzes the same requirement using two prompt strategies:

- **Zero-shot:** analyzes the requirement without example answers.
- **Few-shot:** includes labeled examples in the prompt.

The script prints both analyses and a comparison table.

### Lab 1.6: Retrieval-augmented analysis

[`lab1.6.py`](./lab1.6.py) generates 1,040 example requirements from templates, stores them in an in-memory ChromaDB collection, retrieves three similar examples, and asks Gemini to analyze a target requirement using those examples.

## Analysis output

Each analysis contains:

- `is_ambiguous`: whether the requirement needs clarification.
- `ambiguity_type`: one or more of Lexical, Syntactic, Semantic, Pragmatic, or Uncertainty.
- `trigger_words`: phrases in the requirement that support the assessment.
- `severity`: High, Medium, Low, or None.
- `explanation`: a concise reason for the assessment.
- `suggested_rewrite`: a clearer version, or `null` when the requirement is clear.

## Setup

Use Python 3. Create and activate a virtual environment in PowerShell, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install google-genai pydantic pandas chromadb
```

Set your Gemini API key in the current PowerShell session and run a lab:

```powershell
$env:GEMINI_KEY = "YOUR_GEMINI_API_KEY"
.\.venv\Scripts\python.exe .\llab1.5.py
```

To run Lab 1.6 instead:

```powershell
.\.venv\Scripts\python.exe .\lab1.6.py
```

Keep the API key private. API requests may be subject to account quotas and billing.

## Project files

- [`llab1.5.py`](./llab1.5.py): zero-shot and few-shot analysis.
- [`lab1.6.py`](./lab1.6.py): retrieval-augmented analysis.
- [`zero_shot_prompt.txt`](./zero_shot_prompt.txt): standalone zero-shot prompt.
- [`few_shot_prompt.txt`](./few_shot_prompt.txt): standalone few-shot prompt with examples.
- [`requirements.json`](./requirements.json) and [`requirements.csv`](./requirements.csv): curated requirement examples in JSON and CSV formats.
