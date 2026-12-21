import pymupdf as fitz
MAX_PAGES = 100
MAX_TEXT_LENGTH = 500000


def extract_pdf_text(file_path):

    extracted_pages = []
    total_length = 0

    with fitz.open(file_path) as document:

        if not document.is_pdf:
            raise ValueError("Invalid PDF document.")

        if document.needs_pass:
            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        if len(document) > MAX_PAGES:
            raise ValueError("Maximum 100 pages allowed.")

        for page_number, page in enumerate(
            document, start=1
        ):

            text = page.get_text("text", sort=True).strip()

            total_length += len(text)

            if total_length > MAX_TEXT_LENGTH:
                raise ValueError("PDF contains too much text.")

            if text:
                extracted_pages.append(
                    f"--- Page {page_number} ---\n{text}"
                )

    full_text = "\n\n".join(extracted_pages)

    if not full_text.strip():
        raise ValueError(
            "No readable text found. "
            "Please use manual text entry instead."
        )

    return full_text