
import os
import boto3

from dotenv import load_dotenv

load_dotenv()

def upload_submission(
    uploaded_file,
    submission_id: str
) -> str:
    """
    Upload an email submission to S3.
    """

    bucket_name = os.environ["SUBMISSION_SOURCE_BUCKET"]

    s3_client = boto3.client("s3")

    filename = uploaded_file.name

    object_key = (
        f"incoming/{submission_id}/original{os.path.splitext(filename)[1].lower()}"
    )

    s3_client.upload_fileobj(
        uploaded_file,
        bucket_name,
        object_key,
        ExtraArgs={
            "ContentType": "application/octet-stream"
        }
    )

    return object_key
