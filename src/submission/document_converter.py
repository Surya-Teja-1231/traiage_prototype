
import os
import fitz
from docx import Document
from pathlib import Path

def convert_pdf_to_images(
    pdf_path: str,
    output_dir: str,
    dpi: int = 150
) -> list:
    """
    Convert each PDF page into a PNG image.
    """

    os.makedirs(output_dir, exist_ok=True)

    pdf_document = fitz.open(pdf_path)
    image_paths = []

    try:
        for page_number, page in enumerate(pdf_document, start=1):

            matrix = fitz.Matrix(dpi / 72, dpi / 72)
            pixmap = page.get_pixmap(
                matrix=matrix,
                alpha=False
            )

            image_path = os.path.join(
                output_dir,
                f"page_{page_number}.png"
            )

            pixmap.save(image_path)
            image_paths.append(image_path)

    finally:
        pdf_document.close()

    return image_paths


def extract_docx_content(docx_path: str) -> str:
    """
    Extract paragraphs and tables from a Word document.
    """

    document = Document(docx_path)

    content = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            content.append(text)

    for table_index, table in enumerate(
        document.tables, start=1
    ):
        content.append(f"\nTable {table_index}:")

        for row in table.rows:
            row_data = [
                cell.text.strip()
                for cell in row.cells
            ]

            content.append(" | ".join(row_data))

    return "\n".join(content)


def process_document_attachment(
    attachment: dict,
    output_dir: str
) -> dict:
    """
    Process an attachment based on its file type.
    """

    file_type = attachment["file_type"]

    if not attachment["supported"]:
        return {
            "filename": attachment["filename"],
            "file_type": file_type,
            "content": "",
            "image_paths": [],
            "status": "unsupported"
        }

    if file_type == "pdf":

        image_dir = os.path.join(
            output_dir,
            Path(attachment["filename"]).stem
        )

        image_paths = convert_pdf_to_images(
            attachment["file_path"],
            image_dir
        )

        return {
            "filename": attachment["filename"],
            "file_type": "pdf",
            "content": "",
            "image_paths": image_paths,
            "status": "success"
        }

    elif file_type == "docx":

        content = extract_docx_content(
            attachment["file_path"]
        )

        return {
            "filename": attachment["filename"],
            "file_type": "docx",
            "content": content,
            "image_paths": [],
            "status": "success"
        }

    return {
        "filename": attachment["filename"],
        "file_type": file_type,
        "content": "",
        "image_paths": [],
        "status": "unsupported"
    }
