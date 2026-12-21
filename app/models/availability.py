from app.extensions import db
from app.ownership.models import UserOwnershipMixin


class Availability(db.Model, UserOwnershipMixin):
    __tablename__ = "availability"

    id = db.Column(db.Integer, primary_key=True)

    day_of_week = db.Column(
        db.Integer,
        nullable=False
    )

    start_time = db.Column(
        db.Time,
        nullable=False
    )

    end_time = db.Column(
        db.Time,
        nullable=False
    )

    is_active = db.Column(
        db.Boolean,
        default=True
    )