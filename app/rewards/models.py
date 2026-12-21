from datetime import datetime, timezone

from app.extensions import db
from app.ownership.models import UserOwnershipMixin


class RewardPreference(db.Model, UserOwnershipMixin):

    __tablename__ = "reward_preferences"

    id = db.Column(

        db.Integer,

        primary_key=True

    )

    name = db.Column(

        db.String(100),

        nullable=False

    )

    reward_type = db.Column(

        db.String(30),

        nullable=False,

        default="custom"

    )

    url = db.Column(

        db.String(2048),

        nullable=False

    )

    is_active = db.Column(

        db.Boolean,

        default=True,

        nullable=False

    )

    created_at = db.Column(

        db.DateTime,

        default=lambda: datetime.now(

            timezone.utc

        ).replace(tzinfo=None),

        nullable=False

    )

    def __repr__(self):

        return f"<RewardPreference {self.name}>"