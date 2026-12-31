
import os
import base64

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

def encode_image(image_path: str) -> str:
    with open(image_path, "rb") as image_file:
        return base64.b64encode(
            image_file.read()
        ).decode("utf-8")



def interpret_submission(
    email_data: dict,
    document_results: list[dict]
) -> str:

    import os
    import base64
    from groq import Groq

    client = Groq(
        api_key=os.environ["GROQ_API_KEY"]
    )

    vision_model = os.environ["GROQ_MODEL_VISION"]
    text_model = os.environ["GROQ_MODEL_TEXT"]

    extracted_documents = []

    # Stage 1: Interpret PDF images

    for document in document_results:

        if document["file_type"] == "pdf":

            image_paths = document.get("image_paths", [])

            for index in range(0, len(image_paths), 3):

                batch = image_paths[index:index + 3]

                content = [{
                    "type": "text",
                    "text": (
                        f"Analyse {document['filename']}. "
                        "Extract all relevant insurance information "
                        "from these pages. Preserve tables, names, "
                        "dates and amounts. Do not guess."
                    )
                }]

                for image_path in batch:

                    encoded_image = encode_image(image_path)

                    content.append({
                        "type": "image_url",
                        "image_url": {
                            "url": (
                                f"data:image/png;base64,{encoded_image}"
                            )
                        }
                    })

                response = client.chat.completions.create(
                    model=vision_model,
                    messages=[{
                        "role": "user",
                        "content": content
                    }],
                    temperature=0.1
                )

                extracted_documents.append(
                    f"PDF: {document['filename']}\n"
                    f"{response.choices[0].message.content}"
                )

        elif document["file_type"] == "docx":

            extracted_documents.append(
                f"Word Document: {document['filename']}\n"
                f"{document.get('content', '')}"
            )

    # Stage 2: Generate final Markdown

    document_context = "\n\n".join(extracted_documents)

    prompt = f"""
You are an insurance submission document analyst.

Interpret the email and its attachments.

Generate structured Markdown with:

# Email Submission
## Email Details
## Email Body
## Applicant Information
## Insurance Product Information
## Attachment Details
## Important Information
## Missing Information

Do not invent information. Preserve important details.

EMAIL:
Subject: {email_data.get("subject", "")}
Sender: {email_data.get("sender", "")}
Date: {email_data.get("date", "")}

Body:
{email_data.get("body", "")}

ATTACHMENT INFORMATION:
{document_context}
"""

    response = client.chat.completions.create(
        model=text_model,
        messages=[{
            "role": "user",
            "content": prompt
        }],
        temperature=0.1
    )

    return response.choices[0].message.content
