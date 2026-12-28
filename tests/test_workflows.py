import io
import json
import pymupdf
from flask.testing import FlaskClient
import re
from datetime import datetime, timedelta

import pytest

from app import create_app
from app.rewards.models import RewardPreference
from app.models import QuizQuestion
from app.extensions import db
from app.models import (Course, Syllabus, Task, StudySession, FocusSession,
                        Topic, StudyMaterial, Quiz, QuizAttempt)

from config import Config
from tests.test_quiz_generator import SAMPLE_CONTENT


class FormClient(FlaskClient):
    def post(self, path, **kwargs):
        html = self.get("/auth/login", follow_redirects=True).text
        token = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)[1]
        kwargs.setdefault("data", {})["csrf_token"] = token
        return super().post(path, **kwargs)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{tmp_path}/demo.db")
    monkeypatch.setattr(Config, "SECRET_KEY", "demo-only")
    monkeypatch.setattr(Config, "UPLOAD_FOLDER", str(tmp_path / "files"))
    monkeypatch.setattr(Config, "ENABLE_SELF_REGISTRATION", True)
    monkeypatch.setattr(Config, "OWNERSHIP_READY", True)
    application = create_app()
    application.testing = True
    application.test_client_class = FormClient
    yield application
    with application.app_context():
        db.engine.dispose()


password = "demo-only-long-password"


def login(client, pw=password):
    return client.post("/auth/login", data=dict(username="student", password=pw))


def student(app):
    client = app.test_client()
    assert client.post("/auth/register", data=dict(username="student",
        display_name="Demo", password=password, confirm_password=password)).status_code == 302
    assert login(client).location == "/"
    return client


def test_account(app):
    client = student(app)
    other = app.test_client()
    login(other)
    profile = "/auth/profile"
    assert "Profile &amp; settings" in client.get(profile).text
    client.post(profile, data=dict(action="name", display_name="Student One"))
    assert "Student One" in client.get(profile).text
    response = client.post(profile, data=dict(action="code", current_password=password))
    code = re.search("<code>(.+?)</code>", response.text)[1]
    assert code not in client.get(profile).text
    client.post("/auth/logout")
    assert client.get("/").location == "/auth/login"
    assert client.get("/auth/recover").status_code == 200
    new = password + "changed"
    data = dict(code=code, password=new, confirm_password=new)
    assert client.post("/auth/recover", data=data).location == "/auth/login"
    assert "already used" in client.post("/auth/recover", data=data).text
    assert other.get("/").location == "/auth/login"
    assert login(client).status_code == 200
    assert login(client, new).location == "/"
    assert client.post(profile, data=dict(action="password", current_password=new,
        password=password, confirm_password=password)).location == profile
    assert client.get("/").status_code == 200
    assert login(other).location == "/"


def test_student_workflow(app):
    c = student(app)

    def first(model):
        with app.app_context():
            row = model.query.first()
            assert row is not None, model.__name__
            return row.id

    def post(path, **data):
        response = c.post(path, data=data, follow_redirects=True)
        assert response.status_code == 200, response.text[:300]
        return response

    assert "Start with a course" in c.get("/").text
    assert "No pending sessions" in c.get("/sessions/focus").text
    post("/courses/add", name="Data Structures", code="CS101")
    course = first(Course)
    year = datetime.now().year + 1
    text = f"Course Data Structures\nHomework 1 is due January 25, {year}."
    post("/syllabus/upload", course_id=course, input_method="text", syllabus_text=text)
    syllabus = first(Syllabus)
    result = post(f"/syllabus/{syllabus}/analyze", academic_year=year)
    tasks = json.loads(re.search(r'id="analysis-data">(.*?)</script>', result.text, re.S)[1])
    assert tasks
    post(f"/syllabus/{syllabus}/confirm", tasks_json=json.dumps(tasks))
    first(Task)
    assert "Study recommendations" in c.get("/").text
    post("/availability/add", day_of_week=(datetime.now().weekday()+1)%7,
         start_time="09:00", end_time="13:00")
    post("/schedule/generate", days=7, session_minutes=25, break_minutes=5, max_daily_minutes=120)
    sid = first(StudySession)
    assert "Start focus session" in c.get("/sessions/focus").text
    path = f"/sessions/{sid}"
    post("/rewards/add", name="Walk", reward_type="custom", url="")
    rid = first(RewardPreference)
    reward = f"/rewards/session/{sid}/open/{rid}"
    assert "Complete your study session" in post(reward).text
    post(path + "/start")
    assert c.get("/sessions/focus").location == path
    post(path + "/pause")
    post(path + "/resume")
    with app.app_context():
        focus = FocusSession.query.one()
        focus.started_at -= timedelta(hours=2)
        db.session.commit()
    post(path + "/complete")
    with app.app_context():
        assert db.session.get(StudySession, sid).status == "completed"
    assert "Enjoy your reward: Walk!" in post(reward).text
    assert re.search(r"Rewards Earned</p>\s*<h2>1</h2>", c.get("/").text)
    post("/topics/import-tasks")
    tid = first(Topic)
    post("/materials/notes", topic_id=tid, title="Class notes", content=SAMPLE_CONTENT)
    first(StudyMaterial)
    post("/quizzes/generate", topic_id=tid, question_count=3)
    qid = first(Quiz)
    post(f"/quizzes/{qid}/start")
    attempt = first(QuizAttempt)
    with app.app_context():
        answers = [(q.id, q.correct_answer) for q in QuizQuestion.query.all()]
    assert len(answers) == 3
    for question_id, answer in answers:
        post(f"/quizzes/attempt/{attempt}/answer", question_id=question_id, student_answer=answer)
    post(f"/quizzes/attempt/{attempt}/submit")
    with app.app_context():
        result = db.session.get(QuizAttempt, attempt)
        assert result.status == "completed"
        assert result.score == 100
    for path in ["/analytics/", "/rewards/", "/topics/", "/tasks/", "/materials/", "/quizzes/"]:
        assert c.get(path).status_code == 200


def test_pdf_syllabus(app):
    client = student(app)
    client.post("/courses/add", data=dict(name="Calculus", code="MATH"))
    with app.app_context():
        cid = Course.query.one().id
    with pymupdf.open() as doc:
        doc.new_page().insert_text((50, 60), "Final Exam is on May 10, 2027.")
        payload = io.BytesIO(doc.tobytes())
    client.post("/syllabus/upload", data=dict(course_id=cid, input_method="pdf",
                syllabus=(payload, "course.pdf")))
    with app.app_context():
        item = Syllabus.query.one()
        assert "Final Exam" in item.extracted_text
        sid = item.id
    result = client.post(f"/syllabus/{sid}/analyze")
    assert "Final Exam" in result.text
