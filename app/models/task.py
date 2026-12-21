from app.extensions import db


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)

    task_type = db.Column(
        db.String(30),
        default="study"
    )

    due_date = db.Column(db.DateTime)

    estimated_minutes = db.Column(
        db.Integer,
        default=60
    )

    completed_minutes = db.Column(
        db.Integer,
        default=0
    )

    priority = db.Column(db.Float, default=0)
    completed = db.Column(db.Boolean, default=False)
    confirmed = db.Column(db.Boolean, default=False)

    source = db.Column(
        db.String(30),
        default="manual"
    )

    @property
    def remaining_minutes(self):
        return max(
            0,
            self.estimated_minutes - self.completed_minutes
        )