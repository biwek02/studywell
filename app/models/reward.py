from app.extensions import db
from app.ownership.models import UserOwnershipMixin

class Reward(db.Model, UserOwnershipMixin):
    __tablename__ = "rewards"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    reward_type = db.Column(
        db.String(30),
        default="website"
    )

    url = db.Column(db.String(2048))

    required_study_minutes = db.Column(
        db.Integer,
        default=30
    )

    reward_minutes = db.Column(
        db.Integer,
        default=10
    )

    is_active = db.Column(
        db.Boolean,
        default=True
    )