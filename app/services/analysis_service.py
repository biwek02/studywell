from app.ai_engine.syllabus_analyzer import analyze_syllabus


def analyze_academic_content(syllabus, academic_year=None):

    if syllabus is None:
        raise ValueError("Syllabus not found.")

    text = (syllabus.extracted_text or "").strip()

    if not text:
        raise ValueError("No academic content available.")

    if syllabus.course is None:
        raise ValueError("Associated course not found.")

    difficulty = syllabus.course.difficulty or 3

    difficulty = max(1, min(5, int(difficulty)))

    if academic_year is not None:

        academic_year = int(academic_year)

        if not 1900 <= academic_year <= 2100:
            raise ValueError("Invalid academic year.")

    result = analyze_syllabus(
        text=text,
        difficulty=difficulty,
        academic_year=academic_year
    )

    if not isinstance(result, dict):
        raise ValueError("Invalid AI analysis result.")

    print("\n===== AI ANALYSIS REPORT =====")
    print("Syllabus ID:", syllabus.id)
    print("Course:", syllabus.course.name)
    print("Text characters:", len(text))
    print("Difficulty:", difficulty)
    print("Engine:", result["engine"])
    print("Tasks:", result["summary"]["total_tasks"])
    print("Topics:", result["summary"]["total_topics"])
    print("===== ANALYSIS COMPLETED =====\n")

    return result