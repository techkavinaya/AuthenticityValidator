from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100), unique=True)

    email = db.Column(db.String(120), unique=True)

    password = db.Column(db.String(200))

class Document(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    filename = db.Column(db.String(250))

    filepath = db.Column(db.String(300))

    extracted_text = db.Column(db.Text)

    processed_text = db.Column(db.Text)

    plagiarism_score = db.Column(db.Float)

    ai_score = db.Column(db.Float)

    grammar_errors = db.Column(db.Integer)

    readability_score = db.Column(db.Float)

    authenticity_score = db.Column(db.Float)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id')
    )