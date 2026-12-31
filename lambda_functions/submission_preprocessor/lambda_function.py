
import os
import json
import tempfile
import logging

import boto3
from urllib.parse import unquote_plus

from src.submission.email_parser import parse_email
from src.submission.attachment_processor import process_attachments
from src.submission.document_converter import process_document_attachment
from src.submission.llm_interpreter import interpret_submission


logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")

SOURCE_BUCKET = os.environ["SOURCE_BUCKET"]
PROCESSED_BUCKET = os.environ["PROCESSED_BUCKET"]


def process_submission(bucket: str, object_key: str):

    filename = os.path.basename(object_key)

    submission_id = object_key.split("/")[1]

    logger.info(
        f"Processing submission: {submission_id}"
    )

    with tempfile.TemporaryDirectory() as temp_dir:

        # 1. Download original email

        email_path = os.path.join(temp_dir, filename)

        s3_client.download_file(
            bucket,
            object_key,
            email_path
        )

        # 2. Extract email content

        email_data = parse_email(email_path)

        # 3. Extract attachments

        attachment_dir = os.path.join(
            temp_dir,
            "attachments"
        )

        attachments = process_attachments(
            email_path,
            attachment_dir
        )

        # 4. Process attachments

        document_results = []

        for attachment in attachments:

            result = process_document_attachment(
                attachment,
                os.path.join(temp_dir, "documents")
            )

            document_results.append(result)

        # 5. Generate Markdown using Groq

        markdown_content = interpret_submission(
            email_data,
            document_results
        )

        # 6. Save Markdown to S3

        output_key = (
            f"processed/{submission_id}/submission.md"
        )

        s3_client.put_object(
            Bucket=PROCESSED_BUCKET,
            Key=output_key,
            Body=markdown_content.encode("utf-8"),
            ContentType="text/markdown; charset=utf-8"
        )

        logger.info(
            f"Submission processed successfully: {submission_id}"
        )

        return {
            "submission_id": submission_id,
            "output_key": output_key,
            "status": "success"
        }


def lambda_handler(event, context):

    results = []

    for record in event.get("Records", []):

        # SQS message contains the S3 event notification

        s3_event = json.loads(record["body"])

        for s3_record in s3_event.get("Records", []):

            bucket = s3_record["s3"]["bucket"]["name"]

            object_key = unquote_plus(
                s3_record["s3"]["object"]["key"]
            )

            if bucket != SOURCE_BUCKET:
                raise ValueError(
                    f"Unexpected source bucket: {bucket}"
                )

            if not object_key.startswith("incoming/"):
                logger.warning(
                    f"Skipping unexpected object: {object_key}"
                )
                continue

            result = process_submission(
                bucket,
                object_key
            )

            results.append(result)

    return {
        "statusCode": 200,
        "results": results
    }
