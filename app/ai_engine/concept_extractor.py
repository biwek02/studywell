import re

from collections import Counter
from functools import lru_cache

import spacy


# ============================================================
# STUDYAI — CONCEPT EXTRACTION ENGINE
# ============================================================

MAX_CONTENT_LENGTH = 30000

MIN_SENTENCE_WORDS = 4

MAX_SENTENCE_WORDS = 55

MAX_CONCEPTS = 100


# ============================================================
# LIGHTWEIGHT NLP MODEL
# ============================================================

@lru_cache(maxsize=1)
def get_nlp():

    nlp = spacy.blank("en")

    nlp.add_pipe("sentencizer")

    return nlp


# ============================================================
# TEXT PREPROCESSING
# ============================================================

def clean_quiz_text(text):

    if not isinstance(text, str):

        raise ValueError(
            "Study content must be text."
        )

    text = text[:MAX_CONTENT_LENGTH]

    text = text.replace("\x00", "")

    text = text.replace("\r\n", "\n")

    text = text.replace("\r", "\n")

    # Reconnect wrapped PDF lines

    text = re.sub(
        r"(?<!\n)\n(?!\n)",
        " ",
        text
    )

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


# ============================================================
# SENTENCE SEGMENTATION
# ============================================================

def extract_sentences(text):

    text = clean_quiz_text(text)

    if not text:

        return []

    nlp = get_nlp()

    sentences = []

    seen = set()

    paragraphs = re.split(
        r"\n\s*\n",
        text
    )

    for paragraph in paragraphs:

        document = nlp(paragraph)

        for sentence in document.sents:

            value = sentence.text.strip()

            value = re.sub(
                r"^[•●▪\-]\s*",
                "",
                value
            )

            value = re.sub(
                r"^\d+[.)]\s+",
                "",
                value
            )

            word_count = len(value.split())

            if word_count < MIN_SENTENCE_WORDS:

                continue

            if word_count > MAX_SENTENCE_WORDS:

                continue

            if value.endswith("?"):

                continue

            if re.search(
                r"https?://|www\.",
                value,
                re.IGNORECASE
            ):

                continue

            normalized = value.casefold()

            if normalized in seen:

                continue

            seen.add(normalized)

            sentences.append(value)

    return sentences


# ============================================================
# ACADEMIC DEFINITION PATTERNS
# ============================================================

DEFINITION_PATTERNS = [

    (
        "definition",

        re.compile(
            r"^(?P<concept>.+?)\s+"
            r"(?P<relation>is defined as|are defined as)"
            r"\s+(?P<definition>.+)$",
            re.IGNORECASE
        )
    ),

    (
        "reference",

        re.compile(
            r"^(?P<concept>.+?)\s+"
            r"(?P<relation>refers to|refer to)"
            r"\s+(?P<definition>.+)$",
            re.IGNORECASE
        )
    ),

    (
        "meaning",

        re.compile(
            r"^(?P<concept>.+?)\s+"
            r"(?P<relation>means|mean)"
            r"\s+(?P<definition>.+)$",
            re.IGNORECASE
        )
    ),

    (
        "purpose",

        re.compile(
            r"^(?P<concept>.+?)\s+"
            r"(?P<relation>is used to|are used to)"
            r"\s+(?P<definition>.+)$",
            re.IGNORECASE
        )
    ),

    (
        "composition",

        re.compile(
            r"^(?P<concept>.+?)\s+"
            r"(?P<relation>consists of|consist of)"
            r"\s+(?P<definition>.+)$",
            re.IGNORECASE
        )
    ),

    (
        "general",

        re.compile(
            r"^(?P<concept>.+?)\s+"
            r"(?P<relation>is|are)"
            r"\s+(?P<definition>.+)$",
            re.IGNORECASE
        )
    )

]


# ============================================================
# INVALID CONCEPT FILTER
# ============================================================

INVALID_CONCEPTS = {

    "it",
    "this",
    "that",
    "these",
    "those",
    "they",
    "he",
    "she",
    "we",
    "you",
    "i",
    "there",
    "here",
    "which",
    "what",
    "something",
    "everything",
    "nothing",
    "example",
    "following",
    "answer",
    "question"

}


# ============================================================
# CLEAN CONCEPT NAME
# ============================================================

def clean_concept(concept):

    concept = concept.strip()

    concept = re.sub(
        r"^(a|an|the)\s+",
        "",
        concept,
        flags=re.IGNORECASE
    )

    concept = re.sub(
        r"\s+",
        " ",
        concept
    )

    return concept.strip(" ,:;.")


# ============================================================
# VALIDATE EXTRACTED CONCEPT
# ============================================================

def is_valid_concept(concept):

    if not concept:

        return False

    if len(concept) < 2:

        return False

    if len(concept) > 100:

        return False

    if len(concept.split()) > 8:

        return False

    if concept.casefold() in INVALID_CONCEPTS:

        return False

    if not re.search(
        r"[A-Za-z]",
        concept
    ):

        return False

    if re.search(
        r"[?!;,]",
        concept
    ):

        return False

    if re.search(
        r"^(if|when|while|because|although|however)\b",
        concept,
        re.IGNORECASE
    ):

        return False

    return True


# ============================================================
# EXTRACT DEFINITION FROM A SENTENCE
# ============================================================

def extract_definition(sentence):

    cleaned_sentence = sentence.strip()

    cleaned_sentence = cleaned_sentence.rstrip(
        ".!;"
    )

    for pattern_type, pattern in DEFINITION_PATTERNS:

        match = pattern.match(
            cleaned_sentence
        )

        if not match:

            continue

        concept = clean_concept(
            match.group("concept")
        )

        definition = match.group(
            "definition"
        ).strip()

        relation = match.group(
            "relation"
        ).strip()

        if not is_valid_concept(concept):

            continue

        if len(definition.split()) < 3:

            continue

        if len(definition) > 400:

            continue

        # Avoid negative or uncertain statements

        if re.match(
            r"^(not|never|sometimes|possibly|perhaps)\b",
            definition,
            re.IGNORECASE
        ):

            continue

        # Avoid circular questions

        if concept.casefold() in definition.casefold():

            continue

        return {

            "concept": concept,

            "definition": definition,

            "relation": relation,

            "source_sentence": sentence,

            "pattern_type": pattern_type

        }

    return None


# ============================================================
# CONCEPT IMPORTANCE SCORING
# ============================================================

def calculate_concept_score(
    concept_data,
    full_text
):

    concept = concept_data["concept"]

    definition = concept_data["definition"]

    pattern_type = concept_data["pattern_type"]

    score = 0

    if pattern_type == "definition":

        score += 40

    elif pattern_type in (
        "meaning",
        "reference"
    ):

        score += 35

    elif pattern_type in (
        "purpose",
        "composition"
    ):

        score += 30

    else:

        score += 25

    frequency = len(

        re.findall(
            rf"(?<!\w){re.escape(concept)}(?!\w)",
            full_text,
            re.IGNORECASE
        )

    )

    score += min(
        frequency * 5,
        25
    )

    if 1 <= len(concept.split()) <= 4:

        score += 15

    if 4 <= len(definition.split()) <= 25:

        score += 15

    if len(concept) >= 4:

        score += 5

    return min(
        score,
        100
    )


# ============================================================
# EXTRACT ALL ACADEMIC CONCEPTS
# ============================================================

def extract_concepts(text):

    cleaned_text = clean_quiz_text(text)

    sentences = extract_sentences(
        cleaned_text
    )

    concepts = []

    seen = set()

    for sentence in sentences:

        result = extract_definition(
            sentence
        )

        if result is None:

            continue

        key = result["concept"].casefold()

        if key in seen:

            continue

        result["importance_score"] = (
            calculate_concept_score(
                result,
                cleaned_text
            )
        )

        concepts.append(result)

        seen.add(key)

        if len(concepts) >= MAX_CONCEPTS:

            break

    concepts.sort(

        key=lambda item: item[
            "importance_score"
        ],

        reverse=True

    )

    return concepts


# ============================================================
# IMPORTANT KEYWORD EXTRACTION
# ============================================================

def extract_keywords(text, limit=15):

    cleaned_text = clean_quiz_text(
        text
    )

    nlp = get_nlp()

    document = nlp(cleaned_text)

    keywords = []

    for token in document:

        if token.is_stop:

            continue

        if token.is_punct:

            continue

        if not token.is_alpha:

            continue

        if len(token.text) < 3:

            continue

        keywords.append(
            token.text.casefold()
        )

    frequency = Counter(
        keywords
    )

    return [

        {

            "keyword": keyword,

            "frequency": count

        }

        for keyword, count in frequency.most_common(
            limit
        )

    ]


# ============================================================
# COMPLETE MATERIAL ANALYSIS
# ============================================================

def analyze_study_content(text):

    cleaned_text = clean_quiz_text(text)

    sentences = extract_sentences(
        cleaned_text
    )

    concepts = extract_concepts(
        cleaned_text
    )

    keywords = extract_keywords(
        cleaned_text
    )

    return {

        "word_count": len(
            cleaned_text.split()
        ),

        "sentence_count": len(
            sentences
        ),

        "concept_count": len(
            concepts
        ),

        "concepts": concepts,

        "keywords": keywords,

        "quiz_available": len(
            concepts
        ) > 0

    }