
import pymupdf
from pathlib import Path


def format_markdown_table(rows):
    """Convert extracted table rows into a Markdown table."""

    if not rows:
        return ""

    cleaned_rows = []

    for row in rows:
        cleaned_row = []

        for cell in row:
            if cell is not None:
                cleaned_cell = str(cell).replace("\n", " ").replace("|", r"\|").strip()
            else:
                cleaned_cell = ""

            cleaned_row.append(cleaned_cell)

        cleaned_rows.append(cleaned_row)


    # Remove completely empty rows
    cleaned_rows = [
        row for row in cleaned_rows if any(row)
    ]

    if not cleaned_rows:
        return ""

    column_count = max(len(row) for row in cleaned_rows)

    # Make every row have the same number of columns
    cleaned_rows = [
        row + [""] * (column_count - len(row))
        for row in cleaned_rows
    ]

    header = cleaned_rows[0]

    markdown = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(["---"] * column_count) + " |"
    ]

    for row in cleaned_rows[1:]:
        markdown.append("| " + " | ".join(row) + " |")

    return "\n".join(markdown)


def extract_pdf_text(pdf_path: str) -> list[dict]:

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    extracted_pages = []

    with pymupdf.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            page_elements = []

            # Detect tables
            table_finder = page.find_tables()

            table_regions = []

            for table in table_finder.tables:

                table_bbox = table.bbox
                table_regions.append(table_bbox)

                table_text = format_markdown_table(
                    table.extract()
                )

                if table_text:
                    page_elements.append({
                        "y": table_bbox[1],
                        "text": table_text,
                        "type": "table"
                    })

            # Extract normal text blocks
            blocks = page.get_text("blocks", sort=True)

            for block in blocks:

                x0, y0, x1, y1 = block[:4]
                text = block[4].strip()

                if not text:
                    continue

                # Skip blocks inside detected table regions
                inside_table = any(
                    x0 >= tx0 - 2
                    and y0 >= ty0 - 2
                    and x1 <= tx1 + 2
                    and y1 <= ty1 + 2
                    for tx0, ty0, tx1, ty1 in table_regions
                )

                if inside_table:
                    continue

                page_elements.append({
                    "y": y0,
                    "text": text,
                    "type": "text"
                })

            # Restore approximate reading order
            page_elements.sort(key=lambda item: item["y"])

            page_text = "\n\n".join(
                item["text"] for item in page_elements
            )

            extracted_pages.append({
                "page_number": page_number,
                "text": page_text,
                "elements": page_elements,
                "needs_ocr": not bool(page_text.strip())
            })

    return extracted_pages
