
import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.environ["GROQ_API_KEY"]
GROQ_MODEL = os.getenv("GROQ_MODEL")

client = Groq(api_key=GROQ_API_KEY)


PRODUCT_CATEGORIES = [
    "Health Insurance",
    "Motor Insurance",
    "Commercial Property Insurance",
    "Term Life Insurance",
    "Education Protection Insurance"
]

def build_classification_prompt(submission_markdown: str) -> str:

    prompt = f"""
You are an Insurance Product Classification Agent.

Your task is to identify the insurance product from
the submitted insurance application.

SUPPORTED PRODUCT CATEGORIES:
{json.dumps(PRODUCT_CATEGORIES, indent=2)}

CLASSIFICATION RULES:

1. Read the complete submission carefully.
2. Identify the insurance product using the information
   explicitly available in the submission.
3. Select only one category from the supported categories.
4. Do not assume or invent information.
5. If the information is insufficient or ambiguous,
   return "unclassified".
6. Provide supporting evidence from the submission.
7. Do not perform underwriting or risk assessment.
8. Do not compare against insurance guidelines.

Return only valid JSON in this format:

{{
    "product_category": "Commercial Property Insurance",
    "confidence": 0.98,
    "evidence": [
        "Building sum insured",
        "Contents sum insured"
    ],
    "status": "classified"
}}

For an unclassified submission, use:

{{
    "product_category": "unclassified",
    "confidence": 0.0,
    "evidence": [],
    "status": "unclassified"
}}

SUBMISSION:
{submission_markdown}
"""

    return prompt



def classify_product(submission_markdown: str) -> dict:

    if not submission_markdown.strip():
        raise ValueError("Submission Markdown cannot be empty.")

    prompt = build_classification_prompt(submission_markdown)

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0
        )

        result = response.choices[0].message.content.strip()

        if result.startswith("```"):
            result = result.replace("```json", "").replace("```", "").strip()

        classification = json.loads(result)

        category = classification.get("product_category")
        confidence = classification.get("confidence")
        evidence = classification.get("evidence")
        status = classification.get("status")

        if category not in PRODUCT_CATEGORIES and category != "unclassified":
            raise ValueError("Invalid product category returned by LLM.")

        if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ValueError("Invalid confidence score.")

        if not isinstance(evidence, list):
            raise ValueError("Evidence must be a list.")

        if status not in ["classified", "unclassified"]:
            raise ValueError("Invalid classification status.")

        if category == "unclassified" and status != "unclassified":
            raise ValueError("Inconsistent classification status.")

        if category != "unclassified" and status != "classified":
            raise ValueError("Inconsistent classification status.")

        return {
            "product_category": category,
            "confidence": confidence,
            "evidence": evidence,
            "status": status
        }

    except json.JSONDecodeError as error:
        raise ValueError("LLM returned invalid JSON.") from error

    except Exception:
        raise

