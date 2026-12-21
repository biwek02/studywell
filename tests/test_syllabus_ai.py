import json

from app.ai_engine.syllabus_analyzer import (
    analyze_syllabus
)


sample = """
Course: Calculus II

Homework 1 is due January 25, 2027.
Quiz 1 is scheduled for February 2, 2027.
Midterm Exam is on February 15, 2027.
Final Exam is on May 10, 2027.

Topics:
Integration Techniques
Arc Length
Geometric Series
Power Series
Taylor Series
Maclaurin Series
"""

result = analyze_syllabus(
    text=sample,
    difficulty=3,
    academic_year=2027
)

assert len(result["tasks"]) == 4
assert len(result["topics"]) == 6
assert result["tasks"][0]["due_date"] == "2027-01-25"
assert result["summary"]["total_minutes"] == 465

print(json.dumps(result, indent=4))

print("\nALL AI ENGINE TESTS PASSED")