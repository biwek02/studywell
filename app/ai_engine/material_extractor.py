import re
import math
import hashlib
import unicodedata

from pathlib import Path

import pymupdf as fitz

# ============================================================
# EXTRACTION CONFIGURATION
# ============================================================

MAX_FILE_SIZE = 8 * 1024 * 1024

MAX_PAGES = 100

MAX_CHARACTERS = 200000

MIN_CHARACTERS = 20

READING_WORDS_PER_MINUTE = 200


# ============================================================
# CLEAN EXTRACTED TEXT
# ============================================================

def clean_material_text(text):

    if not isinstance(text, str):

        raise ValueError(
            "Study material must contain text."
        )

    # Normalize Unicode while preserving mathematical symbols

    text = unicodedata.normalize(
        "NFC",
        text
    )

    # Remove null characters

    text = text.replace(
        "\x00",
        ""
    )

    # Normalize line breaks

    text = text.replace(
        "\r\n",
        "\n"
    )

    text = text.replace(
        "\r",
        "\n"
    )

    # Remove unnecessary control characters

    text = re.sub(
        r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]",
        "",
        text
    )

    # Normalize excessive horizontal spaces

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    # Remove unnecessary spaces around line breaks

    text = re.sub(
        r" *\n *",
        "\n",
        text
    )

    # Normalize excessive blank lines

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


# ============================================================
# VALIDATE TEXT CONTENT
# ============================================================

def validate_material_text(text):

    if not text:

        raise ValueError(
            "No readable study content was found."
        )

    if len(text) < MIN_CHARACTERS:

        raise ValueError(
            "Study material contains too little text."
        )

    if len(text) > MAX_CHARACTERS:

        raise ValueError(
            "Study material exceeds the maximum "
            "allowed text length."
        )

    return True


# ============================================================
# GENERATE CONTENT FINGERPRINT
# ============================================================

def generate_content_hash(text):

    normalized_text = clean_material_text(text)

    normalized_text = re.sub(
        r"\s+",
        " ",
        normalized_text
    ).strip()

    return hashlib.sha256(
        normalized_text.encode("utf-8")
    ).hexdigest()


# ============================================================
# CALCULATE CONTENT STATISTICS
# ============================================================

def calculate_material_statistics(text):

    words = text.split()

    word_count = len(words)

    character_count = len(text)

    reading_minutes = max(

        1,

        math.ceil(
            word_count / READING_WORDS_PER_MINUTE
        )

    )

    return {

        "word_count": word_count,

        "character_count": character_count,

        "reading_minutes": reading_minutes

    }


# ============================================================
# EXTRACT PDF STUDY MATERIAL
# ============================================================

def extract_pdf_material(file):

    if file is None:

        raise ValueError(
            "Please select a PDF file."
        )

    filename = getattr(
        file,
        "filename",
        ""
    ) or ""

    if not filename.strip():

        raise ValueError(
            "The selected file has no filename."
        )

    if Path(filename).suffix.lower() != ".pdf":

        raise ValueError(
            "Only PDF documents are supported."
        )

    # Read only the maximum allowed size plus one byte

    data = file.read(
        MAX_FILE_SIZE + 1
    )

    if not data:

        raise ValueError(
            "The uploaded PDF is empty."
        )

    if len(data) > MAX_FILE_SIZE:

        raise ValueError(
            "PDF file size cannot exceed 8 MB."
        )

    # Basic PDF signature validation

    if not data.startswith(b"%PDF-"):

        raise ValueError(
            "The uploaded file is not a valid PDF."
        )

    extracted_pages = []

    total_characters = 0

    try:

        with fitz.open(
            stream=data,
            filetype="pdf"
        ) as document:

            # Reject password-protected PDFs

            if document.needs_pass:

                raise ValueError(
                    "Password-protected PDFs "
                    "are not supported."
                )

            page_count = document.page_count

            if page_count <= 0:

                raise ValueError(
                    "The PDF contains no pages."
                )

            if page_count > MAX_PAGES:

                raise ValueError(
                    "PDF cannot exceed 100 pages."
                )

            for page in document:

                page_text = page.get_text(
                    "text",
                    sort=True
                )

                total_characters += len(
                    page_text
                )

                if total_characters > MAX_CHARACTERS:

                    raise ValueError(
                        "PDF contains too much text. "
                        "Please upload a smaller section."
                    )

                extracted_pages.append(
                    page_text
                )

    except ValueError:

        raise

    except Exception as error:

        raise ValueError(
            "Unable to read the PDF document."
        ) from error

    # Combine extracted pages

    raw_text = "\n\n".join(
        extracted_pages
    )

    cleaned_text = clean_material_text(
        raw_text
    )

    if not cleaned_text:

        raise ValueError(
            "No selectable text was found. "
            "Scanned or image-only PDFs are not "
            "currently supported."
        )

    validate_material_text(
        cleaned_text
    )

    statistics = calculate_material_statistics(
        cleaned_text
    )

    content_hash = generate_content_hash(
        cleaned_text
    )

    return {

        "material_type": "pdf",

        "original_filename": Path(
            filename.replace("\\", "/")
        ).name[:255],

        "extracted_text": cleaned_text,

        "content_hash": content_hash,

        "word_count": statistics["word_count"],

        "character_count": statistics[
            "character_count"
        ],

        "reading_minutes": statistics[
            "reading_minutes"
        ],

        "page_count": page_count,

        "file_size": len(data),

        "processing_status": "processed"

    }


# ============================================================
# PROCESS MANUALLY ENTERED STUDY NOTES
# ============================================================

def extract_manual_notes(text):

    if not isinstance(text, str):

        raise ValueError(
            "Please enter valid study notes."
        )

    if len(text) > MAX_CHARACTERS:

        raise ValueError(
            "Study notes exceed the maximum length."
        )

    cleaned_text = clean_material_text(
        text
    )

    validate_material_text(
        cleaned_text
    )

    statistics = calculate_material_statistics(
        cleaned_text
    )

    content_hash = generate_content_hash(
        cleaned_text
    )

    return {

        "material_type": "notes",

        "original_filename": None,

        "extracted_text": cleaned_text,

        "content_hash": content_hash,

        "word_count": statistics["word_count"],

        "character_count": statistics[
            "character_count"
        ],

        "reading_minutes": statistics[
            "reading_minutes"
        ],

        "page_count": 0,

        "file_size": len(
            cleaned_text.encode("utf-8")
        ),

        "processing_status": "processed"

    }