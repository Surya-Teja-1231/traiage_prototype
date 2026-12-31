
from email import policy
from email.parser import BytesParser


def extract_eml_content(file_path: str) -> dict:
    """
    Extract email details from an EML file.
    """

    with open(file_path, "rb") as file:
        msg = BytesParser(policy=policy.default).parse(file)

    body = ""
    attachments = []

    for part in msg.walk():

        if part.is_multipart():
            continue

        content_disposition = part.get_content_disposition()
        filename = part.get_filename()

        if content_disposition == "attachment" or filename:
            attachments.append(filename or "unnamed_attachment")
            continue

        content_type = part.get_content_type()

        if content_type == "text/plain" and not body:
            body = part.get_content()

        elif content_type == "text/html" and not body:
            body = part.get_content()

    return {
        "subject": msg.get("subject", ""),
        "sender": msg.get("from", ""),
        "to": msg.get("to", ""),
        "cc": msg.get("cc", ""),
        "date": msg.get("date", ""),
        "body": body,
        "attachments": attachments,
    }
