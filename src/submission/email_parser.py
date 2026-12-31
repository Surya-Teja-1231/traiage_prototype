
from pathlib import Path

from src.submission.msg_extractor import extract_msg_content
from src.submission.eml_extractor import extract_eml_content


def parse_email(file_path: str) -> dict:
    """
    Identify the email format and call the appropriate extractor.
    """

    extension = Path(file_path).suffix.lower()

    if extension == ".msg":
        return extract_msg_content(file_path)

    elif extension == ".eml":
        return extract_eml_content(file_path)

    else:
        raise ValueError(
            f"Unsupported email format: {extension}"
        )
