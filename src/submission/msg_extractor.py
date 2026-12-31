
import extract_msg


def extract_msg_content(file_path: str) -> dict:
    """
    Extract email details from an Outlook MSG file.
    """

    msg = extract_msg.Message(file_path)

    try:
        msg.process()

        return {
            "subject": msg.subject or "",
            "sender": msg.sender or "",
            "to": msg.to or "",
            "cc": msg.cc or "",
            "date": str(msg.date) if msg.date else "",
            "body": msg.body or "",
            "attachments": [
                attachment.longFilename or attachment.shortFilename
                for attachment in msg.attachments
            ],
        }

    finally:
        msg.close()
