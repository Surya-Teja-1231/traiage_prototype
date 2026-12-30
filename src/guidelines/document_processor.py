
import os
import re
from pathlib import Path

from groq import Groq
from dotenv import load_dotenv

from src.guidelines.text_cleaner import clean_text 
from src.guidelines.pdf_extractor import extract_pdf_text

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=api_key)

MODEL_NAME = "openai/gpt-oss-120b"


def get_pdf_files(documents_folder="documents"):

    documents_path = Path(documents_folder)

    if not documents_path.exists():
        raise FileNotFoundError(
            f"Documents folder not found: {documents_path}"
        )

    return sorted(documents_path.glob("*.pdf"))


def convert_text_to_markdown(extracted_text, page_number):

    prompt = f"""
Convert the extracted PDF text into clean, structured Markdown.

SOURCE PAGE: {page_number}

INSTRUCTIONS:

1. Identify headings and subheadings from the source dynamically.
2. Use ### for document section headings and #### for subsections.
3. Do not invent headings or section names.
4. Preserve all original information and wording.
5. Preserve every number, date, condition, limit and technical term.
6. Convert tables into valid Markdown tables.
7. Preserve bullet points and numbered lists.
8. Do not summarise, rewrite or remove content.
9. Do not create a document title.
10. Do not create page headings; Python handles page headings.
11. Do not repeat footer text unnecessarily.
12. Do not add explanations or comments.

If a section continues from a previous page, format its
heading only if that heading is present in the extracted text.
Do not invent a continuation heading.

Return only Markdown.

EXTRACTED TEXT:

{extracted_text}
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a precise PDF-to-Markdown "
                    "document conversion engine. Preserve "
                    "source information faithfully."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.0
    )

    return response.choices[0].message.content.strip()


def clean_markdown(markdown_text):

    lines = markdown_text.splitlines()
    cleaned_lines = []

    for line in lines:

        stripped = line.strip()

        # Remove accidental Markdown code fences
        if stripped.startswith("```"):
            continue

        # Remove page-number-only footer lines
        if re.fullmatch(r"Page\s+\d+", stripped, re.IGNORECASE):
            continue

        # Remove excessive blank lines
        if not stripped and (
            not cleaned_lines or not cleaned_lines[-1].strip()
        ):
            continue

        cleaned_lines.append(line.rstrip())

    return "\n".join(cleaned_lines).strip()


def process_document(pdf_path, output_folder="output"):

    pdf_path = Path(pdf_path)
    output_path = Path(output_folder)

    output_path.mkdir(parents=True, exist_ok=True)

    pages = extract_pdf_text(str(pdf_path))

    document_title = pdf_path.stem.replace("_", " ")

    markdown_content = [
        f"# {document_title}",
        ""
    ]

    for page in pages:

        page_number = page["page_number"]

        print(f"Processing page {page_number}...")

        extracted_text = clean_text(page["text"])

        if not extracted_text.strip():
            continue

        markdown_page = convert_text_to_markdown(
            extracted_text=extracted_text,
            page_number=page_number
        )

        markdown_page = clean_markdown(markdown_page)

        markdown_content.append(
            f"## Page {page_number}"
        )

        markdown_content.append("")
        markdown_content.append(markdown_page)
        markdown_content.append("")

    output_file = output_path / f"{pdf_path.stem}.md"

    output_file.write_text(
        "\n".join(markdown_content),
        encoding="utf-8"
    )

    print(f"Markdown generated: {output_file}")

    return output_file


def process_all_documents(
    documents_folder="documents",
    output_folder="output"
):

    pdf_files = get_pdf_files(documents_folder)

    if not pdf_files:
        print("No PDF files found.")
        return

    print(f"Found {len(pdf_files)} PDF files.")

    for pdf_file in pdf_files:

        print(f"\nProcessing: {pdf_file.name}")

        try:

            output_file = process_document(
                pdf_file,
                output_folder
            )

            print(f"Saved: {output_file}")

        except Exception as error:

            print(
                f"Failed to process {pdf_file.name}: {error}"
            )


if __name__ == "__main__":
    process_all_documents()
