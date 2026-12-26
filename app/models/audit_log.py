import json
from datetime import datetime
from app import db


class AuditLog(db.Model):
    __tablename__ = 'audit_log'

    id         = db.Column(db.Integer, primary_key=True)
    timestamp  = db.Column(db.DateTime, default=datetime.utcnow, index=True, nullable=False)
    event      = db.Column(db.String(50), nullable=False, index=True)
    actor_id   = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    actor_ip   = db.Column(db.String(45))
    project_id = db.Column(db.Integer, nullable=True)
    detail     = db.Column(db.Text)

    actor = db.relationship('User', foreign_keys=[actor_id])

    def set_detail(self, **kwargs):
        self.detail = json.dumps(kwargs)

    def get_detail(self):
        return json.loads(self.detail) if self.detail else {}
