from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user")  # "admin", "superadmin", or "user"
    team = db.Column(db.String(120), nullable=True)  # e.g. "INTL Support", "Domestic Support"
    created_by_admin_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    photo_url = db.Column(db.String(255))

    created_by_admin = db.relationship("User", remote_side=[id], backref="created_users")
    one_to_ones = db.relationship("OneToOne", backref="user", lazy=True)

    def is_admin(self):
        return self.role in {"admin", "superadmin"}

    def is_super_admin(self):
        return self.role == "superadmin"


class OneToOne(db.Model):
    __tablename__ = "one_to_ones"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    month = db.Column(db.String(20), nullable=False)  # e.g. "2026-02"
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default="PENDING")  # PENDING / DONE
    task_points = db.Column(db.Text)  # tasks or points the admin assigns
    point_completion = db.Column(db.Text)  # JSON with point-wise completion data
    completion_comment = db.Column(db.Text)
    difficulties_comment = db.Column(db.Text)
    rating = db.Column(db.Integer)
    admin_rating = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
