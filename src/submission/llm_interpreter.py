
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
    You are an insurance submission document information extractor.

    Your task is to extract and consolidate information found in
    the email and its attachments into a structured Markdown document.

    Generate Markdown using the following sections:

    # Email Submission

    ## Email Details
    Include the email subject, sender, recipient, and date
    based on the available information.

    ## Email Body
    Include the relevant information from the original email body.

    ## Applicant Information
    Extract applicant name, business name, contact details,
    business address, business activity, and other applicant
    details explicitly provided.

    ## Insurance Product Information
    Extract insurance product, coverage details, sum insured,
    policy period, insured location, and other insurance details
    explicitly provided.

    ## Attachment Details
    Summarize the information extracted from each attachment.
    Mention the original attachment filename.

    ## Important Information
    Include declarations, previous claims or incidents,
    risk-control details, and other relevant facts explicitly
    provided in the submitted documents.

    STRICT RULES:

    1. Use only information available in the email and attachments.
    2. Do not invent, assume, infer, or calculate information.
    3. Preserve original values, dates, names, and descriptions.
    4. Consolidate duplicate information without unnecessary repetition.
    5. If information is unavailable, write:
    "Not provided in submitted documents".
    6. If documents contain conflicting information, report both
    values and identify their respective sources.
    7. Do not identify or suggest missing information.
    8. Do not recommend additional documents or requirements.
    9. Do not perform risk assessment or underwriting assessment.
    10. Do not compare information against insurance guidelines.
    11. Do not make eligibility, acceptance, or rejection decisions.

    Return only the consolidated Markdown document.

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
