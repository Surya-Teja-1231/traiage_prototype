
import streamlit as st
import uuid
import os

from datetime import datetime, timezone
from dotenv import load_dotenv

from s3_uploader import upload_submission


load_dotenv()

st.set_page_config(
    page_title="Insurance Submission Analyzer",
    page_icon="📄",
    layout="wide"
)

st.title("Insurance Submission Analyzer")

st.write(
    "Upload an insurance submission email for automated processing."
)

st.divider()

st.subheader("Submission Upload")

uploaded_file = st.file_uploader(
    "Choose an email file",
    type=["msg", "eml"]
)

if uploaded_file is not None:

    st.success(f"Selected file: {uploaded_file.name}")

    if st.button("Submit for Processing", type="primary"):

        file_extension = os.path.splitext(
            uploaded_file.name
        )[1].lower()

        if file_extension not in [".msg", ".eml"]:
            st.error("Unsupported email format.")

        else:

            submission_id = (
                "SUB-"
                + datetime.now(timezone.utc).strftime("%Y%m%d")
                + "-"
                + uuid.uuid4().hex[:8].upper()
            )

            try:
                with st.spinner("Uploading submission to AWS S3..."):

                    object_key = upload_submission(
                        uploaded_file,
                        submission_id
                    )

                st.success("Submission uploaded successfully!")

                st.info(f"Submission ID: {submission_id}")

                st.write(f"S3 Location: `{object_key}`")

            except Exception as error:

                st.error(
                    f"Upload failed: {str(error)}"
                )
