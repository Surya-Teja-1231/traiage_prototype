
from pathlib import Path
import os

from src.submission.email_parser import parse_email


def process_attachments(
    email_file_path: str,
    output_dir: str
) -> list:
    """
    Extract attachments and identify their file types.
    """

    extension = Path(email_file_path).suffix.lower()

    os.makedirs(output_dir, exist_ok=True)

    attachments = []

    if extension == ".msg":
        import extract_msg

        msg = extract_msg.Message(email_file_path)

        try:
            msg.process()

            for index, attachment in enumerate(
                msg.attachments, start=1
            ):
                filename = (
                    attachment.longFilename
                    or attachment.shortFilename
                    or f"attachment_{index}"
                )

                filename = Path(filename).name

                attachment.save(customPath=output_dir)

                file_path = os.path.join(
                    output_dir, filename
                )

                attachments.append(
                    identify_attachment(file_path, filename)
                )

        finally:
            msg.close()

    elif extension == ".eml":
        from email import policy
        from email.parser import BytesParser

        with open(email_file_path, "rb") as file:
            email_message = BytesParser(
                policy=policy.default
            ).parse(file)

        for index, part in enumerate(
            email_message.walk(), start=1
        ):
            if part.is_multipart():
                continue

            filename = part.get_filename()

            if not filename:
                continue

            filename = Path(filename).name

            file_path = os.path.join(
                output_dir, filename
            )

            with open(file_path, "wb") as attachment_file:
                attachment_file.write(
                    part.get_payload(decode=True) or b""
                )

            attachments.append(
                identify_attachment(file_path, filename)
            )

    else:
        raise ValueError(
            f"Unsupported email format: {extension}"
        )

    return attachments


def identify_attachment(
    file_path: str,
    filename: str
) -> dict:
    """
    Identify supported attachment formats.
    """

    extension = Path(filename).suffix.lower()

    supported_formats = {
        ".pdf": "pdf",
        ".docx": "docx"
    }

    return {
        "filename": filename,
        "file_path": file_path,
        "extension": extension,
        "file_type": supported_formats.get(
            extension, "unsupported"
        ),
        "supported": extension in supported_formats
    }
