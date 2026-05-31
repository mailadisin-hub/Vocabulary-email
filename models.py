import secrets
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Word(db.Model):
    __tablename__ = 'words'

    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), nullable=False)
    definition = db.Column(db.Text, nullable=False)
    example = db.Column(db.Text)
    synonyms = db.Column(db.String(500))
    antonyms = db.Column(db.String(500))
    pack_number = db.Column(db.Integer, nullable=False, index=True)
    position_in_pack = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            'word': self.word,
            'definition': self.definition,
            'example': self.example,
            'synonyms': [s.strip() for s in self.synonyms.split(',')] if self.synonyms else [],
            'antonyms': [a.strip() for a in self.antonyms.split(',')] if self.antonyms else [],
        }


class Subscriber(db.Model):
    __tablename__ = 'subscribers'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    name = db.Column(db.String(200))
    subscribed_at = db.Column(db.DateTime, default=datetime.utcnow)
    packs_sent = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    unsubscribe_token = db.Column(
        db.String(64), unique=True, default=lambda: secrets.token_urlsafe(32)
    )


class EmailLog(db.Model):
    __tablename__ = 'email_log'

    id = db.Column(db.Integer, primary_key=True)
    subscriber_id = db.Column(db.Integer, db.ForeignKey('subscribers.id'))
    pack_number = db.Column(db.Integer, nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
