
import sys
import json
import boto3
import os
from urllib.parse import unquote_plus
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from src.guidelines.document_processor import process_document

s3 = boto3.client("s3")

DESTINATION_BUCKET = os.environ["DESTINATION_BUCKET"]


def lambda_handler(event, context):

    print("Received S3 upload event")

    for record in event["Records"]:

        source_bucket = record["s3"]["bucket"]["name"]
        object_key = unquote_plus(record["s3"]["object"]["key"])

        print(f"Source bucket: {source_bucket}")
        print(f"Uploaded file: {object_key}")

        if not object_key.lower().endswith(".pdf"):
            print("Skipping non-PDF file")
            continue

        local_pdf_path = Path("/tmp") / Path(object_key).name

        s3.download_file(
            source_bucket,
            object_key,
            str(local_pdf_path)
        )

        print("PDF downloaded successfully")

        output_file = process_document(
            local_pdf_path,
            "/tmp/output"
        )

        print(f"Markdown generated: {output_file}")

        destination_key = f"{Path(object_key).stem}.md"

        s3.upload_file(
            str(output_file),
            DESTINATION_BUCKET,
            destination_key
        )

        print(
            f"Markdown uploaded to "
            f"{DESTINATION_BUCKET}/{destination_key}"
        )

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Document processing completed successfully"
        })
    }
