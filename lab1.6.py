# Cell 2: Generate >= 1,000 (X, y) examples and store them in ChromaDB
import json
import os
import chromadb
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

# Use Colab Secrets when in Google Colab; fallback to environment variable for local PowerShell
try:
    from google.colab import userdata
    GEMINI_KEY = userdata.get("GEMINI_KEY") or os.environ.get("GEMINI_KEY")
except ImportError:
    GEMINI_KEY = os.environ.get("GEMINI_KEY")

if not GEMINI_KEY:
    raise ValueError(
        "GEMINI_KEY not found. In Colab: add GEMINI_KEY under Tools -> Secrets. "
        "In PowerShell: run $env:GEMINI_KEY='your_key' first."
    )

client = genai.Client(api_key=GEMINI_KEY)
MODEL_NAME = "gemini-3.8-flash"


def build_xy_dataset(num_records: int = 1040) -> list[dict]:
    """Generates >= 1,000 (X, y) requirement examples matching the /data schema."""[cite: 3, 4]
    templates = [
        {
            "is_ambiguous": True,
            "ambiguity_type": ["Lexical", "Uncertainty"],
            "triggers": ["quickly", "should"],
            "severity": "High",
            "x_tmpl": "The {module} service should process {action} requests quickly when {condition} occurs.",
            "exp_tmpl": "'quickly' lacks a quantitative performance threshold and 'should' is a weak modal verb.",
            "rew_tmpl": "The {module} service shall process {action} requests within 500 ms when {condition} occurs.",
        },
        {
            "is_ambiguous": True,
            "ambiguity_type": ["Syntactic", "Pragmatic"],
            "triggers": ["periodically", "can"],
            "severity": "Medium",
            "x_tmpl": "{role_a} and {role_b} with {auth} can approve {artifact} periodically.",
            "exp_tmpl": "Unclear scope of authentication across roles and 'periodically' lacks a fixed interval.",
            "rew_tmpl": "{role_a} and {role_b} with {auth} shall approve {artifact} every 24 hours.",
        },
        {
            "is_ambiguous": True,
            "ambiguity_type": ["Semantic"],
            "triggers": ["permanently", "purge"],
            "severity": "High",
            "x_tmpl": "The {module} shall keep {artifact} permanently and purge {artifact} after {days} days.",
            "exp_tmpl": "Permanent retention conflicts with scheduled deletion after a fixed number of days.",
            "rew_tmpl": "The {module} shall keep {artifact} in active storage for {days} days and archive it to cold storage thereafter.",
        },
        {
            "is_ambiguous": True,
            "ambiguity_type": ["Uncertainty", "Pragmatic"],
            "triggers": ["might", "if necessary"],
            "severity": "Medium",
            "x_tmpl": "When {condition} happens, the {module} might send a notice if necessary.",
            "exp_tmpl": "'might' introduces uncertainty and 'if necessary' leaves trigger conditions undefined.",
            "rew_tmpl": "When {condition} happens, the {module} shall send a notification within 5 seconds.",
        },
        {
            "is_ambiguous": False,
            "ambiguity_type": [],
            "triggers": [],
            "severity": "None",
            "x_tmpl": "The {module} service shall authenticate {action} requests using OAuth 2.0 within 2 seconds.",
            "exp_tmpl": "Clear, testable requirement with 'shall', explicit protocol, and measurable latency limit.",
            "rew_tmpl": None,
        },
    ]

    modules = ["billing", "authentication", "reporting", "audit", "inventory", "notification", "search", "sync"]
    actions = ["refund", "login", "export", "log", "stock", "alert", "query", "replication"]
    conditions = ["high load", "token expiry", "queue delay", "network retry", "timeout", "batch error"]
    roles = [("Admins", "Auditors"), ("Operators", "Leads"), ("Managers", "Reviewers")]
    auths = ["active tokens", "valid API keys", "signed certificates"]
    artifacts = ["audit reports", "invoices", "records", "snapshots"]

    records = []
    for i in range(num_records):
        tpl = templates[i % len(templates)]
        mod = modules[i % len(modules)]
        act = actions[(i // 2) % len(actions)]
        cond = conditions[(i // 3) % len(conditions)]
        role_a, role_b = roles[i % len(roles)]
        auth = auths[i % len(auths)]
        art = artifacts[i % len(artifacts)]
        days = 30 + (i % 330)

        x_text = tpl["x_tmpl"].format(
            module=mod, action=act, condition=cond,
            role_a=role_a, role_b=role_b, auth=auth,
            artifact=art, days=days
        )
        rewrite_val = (
            tpl["rew_tmpl"].format(
                module=mod, action=act, condition=cond,
                role_a=role_a, role_b=role_b, auth=auth,
                artifact=art, days=days
            )
            if tpl["rew_tmpl"] is not None
            else None
        )
        y_obj = {
            "is_ambiguous": tpl["is_ambiguous"],
            "ambiguity_type": tpl["ambiguity_type"],
            "trigger_words": tpl["triggers"],
            "severity": tpl["severity"],
            "explanation": tpl["exp_tmpl"],
            "suggested_rewrite": rewrite_val,
        }
        records.append({
            "id": f"REQ-{i + 1:04d}",
            "X": x_text,
            "y": y_obj,
        })
    return records


dataset_xy = build_xy_dataset(num_records=1040)
print(f"Total (X, y) examples generated: {len(dataset_xy)}")

chroma_client = chromadb.Client()
collection = chroma_client.get_or_create_collection(name="requirements_rag_xy")

batch_size = 200
for start in range(0, len(dataset_xy), batch_size):
    batch = dataset_xy[start : start + batch_size]
    collection.upsert(
        ids=[row["id"] for row in batch],
        documents=[row["X"] for row in batch],
        metadatas=[
            {
                "id": row["id"],
                "y_json": json.dumps(row["y"]),
                "severity": row["y"]["severity"],
            }
            for row in batch
        ],
    )

print(f"Total records stored in ChromaDB: {collection.count()}")
# Cell 3: Retrieve 3 similar examples -> Form augmented prompt -> Generate Y
class RagOutputY(BaseModel):
    is_ambiguous: bool
    ambiguity_type: list[str]
    trigger_words: list[str]
    severity: str
    explanation: str
    suggested_rewrite: str | None = None


def retrieve_top_3(query_x: str) -> list[dict]:
    res = collection.query(query_texts=[query_x], n_results=3)
    matches = []
    for doc_x, meta, dist in zip(
        res["documents"][0],
        res["metadatas"][0],
        res["distances"][0],
    ):
        matches.append({
            "id": meta["id"],
            "X": doc_x,
            "y": json.loads(meta["y_json"]),
            "distance": round(float(dist), 4),
        })
    return matches


def run_rag_lab16(new_x: str) -> dict:
    # Step 1: Input X
    print("=== 1. INPUT X ===")
    print(new_x)

    # Step 2: Retrieve 3 most similar examples
    top_3 = retrieve_top_3(new_x)
    print("\n=== 2. RETRIEVED TOP 3 SIMILAR (X, y) EXAMPLES ===")
    for idx, item in enumerate(top_3, start=1):
        print(f"Match {idx} [{item['id']}] (distance={item['distance']}):")
        print(f"  X: {item['X']}")
        print(f"  y: {json.dumps(item['y'])}")

    # Step 3: Form augmented prompt
    augmented_prompt = f"""
You are an expert Requirements Engineering quality assurance agent.
Use the 3 retrieved (X, y) examples below as reference patterns for defect labeling,
trigger word extraction, severity rating, and measurable rewrites.

Retrieved Examples:
{json.dumps(top_3, indent=2)}

Analyze the new requirement X and return valid JSON matching the schema.

New Requirement X:
"{new_x}"
"""
    print("\n=== 3. AUGMENTED PROMPT ===")
    print(augmented_prompt)

    # Step 4: Generate Y
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=augmented_prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=RagOutputY,
        ),
    )
    generated_y = json.loads(response.text)

    print("\n=== 4. GENERATED Y ===")
    print(json.dumps(generated_y, indent=2))
    return generated_y


new_x = "The billing service might process refund requests quickly when queue delay happens."
final_y = run_rag_lab16(new_x)
