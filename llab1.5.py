import json
import os
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

GEMINI_KEY = os.environ.get("GEMINI_KEY")
if not GEMINI_KEY:
    raise ValueError(
        "GEMINI_KEY not set. Run in PowerShell first: $env:GEMINI_KEY='YOUR_ACTUAL_KEY'"
    )

client = genai.Client(api_key=GEMINI_KEY)
MODEL_NAME = "gemini-3.8-flash"
print("Gemini client initialized securely.")


class RequirementAnalysisY(BaseModel):
    is_ambiguous: bool
    ambiguity_type: list[
        Literal["Lexical", "Syntactic", "Semantic", "Pragmatic", "Uncertainty"]
    ] = Field(
        description="Defect labels identified in the requirement"
    )
    trigger_words: list[str] = Field(
        description="Specific vague terms, weak modals, or unclear phrases in X"
    )
    severity: Literal["High", "Medium", "Low", "None"] = Field(
        description="Severity rating"
    )
    explanation: str = Field(description="Concise summary of why X is or isn't ambiguous")
    suggested_rewrite: str | None = Field(
        default=None,
        description="Stage 4: Clear, measurable requirement rewrite or null if unambiguous",
    )


def run_e2e_agent(
    requirement_x: str,
    few_shot_examples: list[dict[str, Any]] | None = None,
    mode_label: str = "Zero-Shot (Prompt 1)",
) -> dict[str, Any]:
    print(f"\n=== {mode_label} ===")
    print(f"[1. DATA UNDERSTANDING] X: {requirement_x}")

    examples_section = ""
    if few_shot_examples:
        formatted_pairs = [
            f"Example {idx}:\nX: {ex['X']}\ny: {json.dumps(ex['y'])}"
            for idx, ex in enumerate(few_shot_examples, start=1)
        ]
        examples_section = (
            "\nReference (X, y) examples:\n" + "\n\n".join(formatted_pairs) + "\n"
        )

    prompt = f"""
You are a single end-to-end Requirements Engineering AI agent that detects ambiguity and uncertainty
in software requirements specifications (SRS).

Process X through all four stages:
1. Data Understanding: inspect grammar, modal verbs (shall, should, may, might), vague terms, and conditions.
2. Reasoning: classify ambiguity/uncertainty, defect types, trigger words, and severity.
3. Inference: produce a consistent structured assessment.
4. Output Generation: return only the fields in the required schema, including a clear explanation
   and a measurable suggested_rewrite (or null if clear).
{examples_section}
Target Requirement X:
"{requirement_x}"
"""

    print("[2 & 3. REASONING & INFERENCE] Calling Gemini API...")
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=RequirementAnalysisY,
        ),
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    result_y = RequirementAnalysisY.model_validate_json(response.text).model_dump(
        mode="json"
    )
    print("[4. OUTPUT GENERATION] Result y:")
    print(json.dumps(result_y, indent=2))
    return result_y


target_x = "The system shall export monthly audit reports quickly if requested by an auditor."

few_shot_pairs = [
    {
        "X": "The system should process user transactions quickly and update the database where appropriate.",
        "y": {
            "is_ambiguous": True,
            "ambiguity_type": ["Lexical", "Uncertainty"],
            "trigger_words": ["quickly", "where appropriate", "should"],
            "severity": "High",
            "explanation": "'quickly' lacks a quantitative performance threshold. 'where appropriate' is subjective. 'should' is a weak modal verb.",
            "suggested_rewrite": "The system shall process user transactions within 500 milliseconds and update the transaction database upon successful execution.",
        },
    },
    {
        "X": "The system shall authenticate user login requests using OAuth 2.0 within 2 seconds of receipt.",
        "y": {
            "is_ambiguous": False,
            "ambiguity_type": [],
            "trigger_words": [],
            "severity": "None",
            "explanation": "Clear, verifiable statement using a definitive modal ('shall') with precise protocol and latency constraints.",
            "suggested_rewrite": None,
        },
    },
    {
        "X": "If an error occurs, the user might be notified if necessary.",
        "y": {
            "is_ambiguous": True,
            "ambiguity_type": ["Uncertainty", "Pragmatic"],
            "trigger_words": ["might", "if necessary"],
            "severity": "High",
            "explanation": "'might' introduces modal uncertainty. 'if necessary' leaves the trigger conditions completely undefined.",
            "suggested_rewrite": "The system shall display an error notification modal with an error code and description within 100 milliseconds of an exception.",
        },
    },
]

zero_shot_out = run_e2e_agent(target_x, few_shot_examples=None, mode_label="Prompt 1: Zero-Shot")
few_shot_out = run_e2e_agent(target_x, few_shot_examples=few_shot_pairs, mode_label="Prompt 2: Few-Shot")

comparison_df = pd.DataFrame([
    {
        "Mode": "Zero-Shot",
        "is_ambiguous": zero_shot_out["is_ambiguous"],
        "ambiguity_type": ", ".join(zero_shot_out["ambiguity_type"]),
        "trigger_words": ", ".join(zero_shot_out["trigger_words"]),
        "severity": zero_shot_out["severity"],
        "suggested_rewrite": zero_shot_out["suggested_rewrite"],
    },
    {
        "Mode": "Few-Shot",
        "is_ambiguous": few_shot_out["is_ambiguous"],
        "ambiguity_type": ", ".join(few_shot_out["ambiguity_type"]),
        "trigger_words": ", ".join(few_shot_out["trigger_words"]),
        "severity": few_shot_out["severity"],
        "suggested_rewrite": few_shot_out["suggested_rewrite"],
    },
])

print("\n=== COMPARISON SUMMARY ===")
print(comparison_df.to_string(index=False))