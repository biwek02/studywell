# Study Well — Intelligent Academic Study Management

Study Well is a Python-based academic productivity application
designed to help students organize coursework, manage deadlines,
build personalized study schedules, and improve learning performance.

## Features

- Multiple course management
- PDF syllabus upload and manual text entry
- NLP-based extraction of academic deadlines and topics
- Adaptive task prioritization
- Personalized automatic study scheduling
- Study countdown timer
- Automatic academic progress tracking
- Browser-based camera focus awareness
- Personalized study rewards
- Automatic practice quiz generation
- Quiz grading and performance analysis
- Weak-topic identification
- Adaptive revision recommendations
- Academic performance dashboard
- User authentication and account ownership filtering

## Artificial Intelligence and Algorithms

Study Well combines natural language processing and rule-based
algorithms without relying on paid generative AI APIs.

### Syllabus Analysis

Extracts academic dates, assignments, examinations, and learning
topics from uploaded PDFs or manually entered text.

### Adaptive Scheduling

Prioritizes academic tasks using deadline urgency, course
difficulty, remaining study time, and student availability.

### Quiz Generation

Generates practice questions from student-provided study
materials and evaluates submitted answers.

### Adaptive Revision

Analyzes quiz performance to identify weak concepts and
recommend personalized revision tasks.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Template Engine | Jinja2 |
| Database | SQLite |
| ORM | SQLAlchemy |
| Natural Language Processing | spaCy |
| PDF Processing | PyMuPDF |
| Authentication | Flask-Login |
| CSRF Protection | Flask-WTF |
| Production Server | Gunicorn |

## Project Structure

```text
study_management/
├── app/
│   ├── ai_engine/
│   ├── auth/
│   ├── models/
│   ├── ownership/
│   ├── rewards/
│   ├── routes/
│   ├── services/
│   ├── static/
│   ├── templates/
│   ├── extensions.py
│   └── __init__.py
├── tests/
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Local Installation

Create a virtual environment:

```bash
python -m venv venv
```

Activate it and install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file using `.env.example` as a template.
Configure a unique secret key before starting the application.

Create the initial owner account:

```bash
python -m flask --app run create-owner
```

Run the application:

```bash
python run.py
```

Visit http://127.0.0.1:5000.

## Privacy and Security

Study Well implements password hashing, CSRF protection,
authenticated routes, and account-specific database queries.

Camera use is optional. Camera previews are not intended
to be recorded or uploaded.

Public registration remains disabled until ownership
verification is complete.

## Testing

The project includes tests for scheduling, NLP extraction,
quiz generation, quiz evaluation, revision recommendations,
and account isolation.

## Limitations

- Rule-based quiz generation may require student review.
- Scanned PDFs may require OCR, which is not currently included.
- Camera awareness does not establish whether a student is studying.
- Persistent database storage is required for long-term deployment.

## Developer

Developed as an independent computer science portfolio project
focused on Python, artificial intelligence, academic productivity,
and full-stack software development.