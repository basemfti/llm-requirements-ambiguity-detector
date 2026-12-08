# Presenter Guide: Requirement Ambiguity Labs

Use this guide as a simple talk track for presenting the project. The quoted lines are suggested wording; adjust them to sound natural in your own voice.

## Opening

> "Software requirements need to be clear enough that developers can build the right thing and testers can verify it. Today I will show two ways an AI model can help find unclear wording: examples in a prompt, and examples retrieved from a collection."

Start by showing this requirement:

> "The system shall export monthly audit reports quickly if requested by an auditor."

Ask the audience: **Which words or details could different people interpret differently?** Give them a moment to notice "quickly" and ask what counts as an auditor's request.

## Explain the result format

> "In this project, X means the original requirement. y means the structured analysis of that requirement."

Briefly explain the fields:

- **is_ambiguous:** Does the requirement need clarification?
- **ambiguity_type:** What kind of ambiguity is present?
- **trigger_words:** Which words or phrases led to that decision?
- **severity:** How serious is the lack of clarity for this example?
- **explanation:** Why was it labeled that way?
- **suggested_rewrite:** How could we make it clearer and easier to test?

The categories are:

- **Lexical:** A vague word or phrase, such as "quickly."
- **Syntactic:** Sentence structure that allows more than one reading.
- **Semantic:** Unclear or conflicting meaning.
- **Pragmatic:** Missing context, conditions, responsibility, or intended use.
- **Uncertainty:** Uncertain or weak wording, such as "might" or "should."

Explain that a clear requirement uses `false`, empty category and trigger lists, severity `None`, and a `null` rewrite. Severity is a qualitative label used in these examples, not a universal measurement.

## Lab 1.5: Compare two prompt strategies

> "Lab 1.5 analyzes the same requirement twice. First, zero-shot prompting gives the model the task and schema, but no worked examples. Then, few-shot prompting adds examples with their expected analyses."

Point out the comparison:

- **Zero-shot:** The model must follow the instructions without examples.
- **Few-shot:** The examples demonstrate the project's labels and answer style.

Invite the audience to compare the trigger words, categories, explanation, and rewrite in the two outputs. The aim is to discuss whether examples made the answer more consistent, not to assume that the few-shot answer is automatically correct.

The runnable implementation is [`llab1.5.py`](./llab1.5.py). [`lab_1_5.ipynb`](./lab_1_5.ipynb) provides the presentation flow and runs that same script, so keep both files together. Its execution cell makes two Gemini API requests.

### Transition to Lab 1.6

> "Lab 1.5 uses examples that were selected in advance. Lab 1.6 changes that: it searches for examples that are similar to the new requirement."

## Lab 1.6: Explain the RAG flow

> "RAG means retrieval-augmented generation. Before asking the model for an analysis, the program retrieves relevant examples and adds them to the prompt."

Walk through the four steps:

1. **Create examples:** The script builds 1,040 examples from fixed templates.
2. **Store examples:** ChromaDB keeps their requirement text and annotations in a temporary, in-memory collection.
3. **Retrieve examples:** For the new requirement, the program finds the three closest examples.
4. **Generate an analysis:** Gemini receives the new requirement plus those examples and returns structured JSON.

Use the built-in target as a discussion prompt:

> "The billing service might process refund requests quickly when queue delay happens."

Ask students which terms they would investigate, then inspect the retrieved examples. Ask: **Are these examples relevant enough to help? Could a misleading match make the answer worse?**

Emphasize that the examples are generated from templates for demonstration; they are not independently verified ground truth. The collection is rebuilt on every run and is not saved between runs.

The runnable demonstration is [`lab1.6.py`](./lab1.6.py).

## Closing

> "The main lesson is that AI can help identify unclear requirements, but people still need to check the evidence, the labels, and the proposed rewrite. A good rewrite should preserve the original intent and make the requirement testable without inventing behavior."

Possible closing questions:

- Which output was easier to understand: zero-shot or few-shot? Why?
- Did the retrieved examples in Lab 1.6 match the new requirement?
- What should a human reviewer check before accepting a suggested rewrite?

## Demo preparation

Run the scripts before presenting, confirm your Gemini API key works, and keep the terminal output ready to show. The scripts use `GEMINI_KEY` from the environment. Do not show or share the key.

On Windows PowerShell, create an environment and install the dependencies once:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install google-genai pydantic pandas chromadb
```

Set the key for the current PowerShell session and run a lab:

```powershell
$env:GEMINI_KEY = "your-Gemini-API-key"
.\.venv\Scripts\python.exe .\llab1.5.py
.\.venv\Scripts\python.exe .\lab1.6.py
```

API requests may be subject to account quotas and billing. A `503 UNAVAILABLE` response means the model is temporarily busy; wait and retry, or use a model supported by your account. The notebook runs the Python script, so both Lab 1.5 entry points use the same model.

## Project files

| File | How it fits the presentation |
|---|---|
| [`llab1.5.py`](./llab1.5.py) | Runnable zero-shot versus few-shot demo. |
| [`lab_1_5.ipynb`](./lab_1_5.ipynb) | Presentation flow and runnable entry point for Lab 1.5. |
| [`lab1.6.py`](./lab1.6.py) | Runnable retrieval-augmented generation demo. |
| [`zero_shot_prompt.txt`](./zero_shot_prompt.txt) | Standalone zero-shot prompt for discussion or manual use. |
| [`few_shot_prompt.txt`](./few_shot_prompt.txt) | Standalone few-shot prompt with worked examples. |
| [`requirements.json`](./requirements.json) | Five curated examples in nested `(X, y)` form. |
| [`requirements.csv`](./requirements.csv) | The same examples in a spreadsheet-friendly table. |

The Python scripts currently define or generate their examples directly; they do not automatically load the CSV or JSON file. The CSV represents lists as semicolon-separated text, while JSON stores them as arrays.
