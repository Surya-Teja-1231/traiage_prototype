
import os
import json
import logging

import boto3

from urllib.parse import unquote_plus
from src.classification.product_classifier import classify_product

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")

SOURCE_BUCKET = os.environ["SOURCE_BUCKET"]
RESULT_BUCKET = os.environ["RESULT_BUCKET"]


def process_submission(submission_id: str):

    logger.info(f"Classifying submission: {submission_id}")

    # 1. Read submission Markdown from S3

    input_key = f"processed/{submission_id}/submission.md"

    response = s3_client.get_object(
        Bucket=SOURCE_BUCKET,
        Key=input_key
    )

    submission_markdown = response["Body"].read().decode("utf-8")

    # 2. Classify insurance product

    classification_result = classify_product(submission_markdown)

    # 3. Save classification result to S3

    output_key = f"classifications/{submission_id}/classification.json"

    s3_client.put_object(
        Bucket=RESULT_BUCKET,
        Key=output_key,
        Body=json.dumps(
            classification_result,
            indent=4
        ).encode("utf-8"),
        ContentType="application/json"
    )

    logger.info(f"Classification completed: {submission_id}")

    return {
        "submission_id": submission_id,
        "classification": classification_result,
        "output_key": output_key,
        "status": "success"
    }


def lambda_handler(event, context):

    results = []

    for record in event.get("Records", []):

        # 1. Read SQS message

        sqs_body = json.loads(record["body"])

        # 2. Read S3 event notification

        for s3_record in sqs_body.get("Records", []):

            bucket = s3_record["s3"]["bucket"]["name"]

            object_key = unquote_plus(
                s3_record["s3"]["object"]["key"]
            )

            if bucket != SOURCE_BUCKET:
                raise ValueError(
                    f"Unexpected source bucket: {bucket}"
                )

            if not object_key.startswith("processed/"):
                logger.warning(
                    f"Skipping unexpected object: {object_key}"
                )
                continue

            if not object_key.endswith("/submission.md"):
                logger.warning(
                    f"Skipping unexpected file: {object_key}"
                )
                continue

            submission_id = object_key.split("/")[1]

            result = process_submission(submission_id)

            results.append(result)

    return {
        "statusCode": 200,
        "results": results
    }
