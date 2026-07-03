import email
import os

from flask import Flask, render_template, redirect, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from models import db, User, Document
from utils.extractor import extract_text

from utils.preprocessing import preprocess_text
from utils.plagiarism import check_plagiarism

from utils.ai_detector import detect_ai
from utils.grammar import grammar_check
from utils.authenticity import calculate_authenticity

from sqlalchemy import func

from flask import send_file
from utils.pdf_report import generate_pdf

from sqlalchemy import func

# -----------------------------------
# Flask App Configuration
# -----------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = "secret123"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

# -----------------------------------
# Initialize Database
# -----------------------------------

db.init_app(app)

# -----------------------------------
# Login Manager
# -----------------------------------

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# -----------------------------------
# Helper Function
# -----------------------------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# -----------------------------------
# Home Page
# -----------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# -----------------------------------
# Register
# -----------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        existing_username = User.query.filter_by(username=username).first()

        if existing_username:
            flash("Username already exists.")
            return redirect("/register")

        existing_email = User.query.filter_by(email=email).first()

        if existing_email:
            flash("Email already exists.")
            return redirect("/register")

        hashed_password = generate_password_hash(password)

        user = User(
            username=username,
            email=email,
            password=hashed_password
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration Successful")

        return redirect("/login")

    return render_template("register.html")


# -----------------------------------
# Login
# -----------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user)

            return redirect("/dashboard")

        flash("Invalid Email or Password")

    return render_template("login.html")


# -----------------------------------
# Dashboard
# -----------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    total_documents = Document.query.filter_by(
        user_id=current_user.id
    ).count()

    average_plagiarism = db.session.query(
        func.avg(Document.plagiarism_score)
    ).filter_by(
        user_id=current_user.id
    ).scalar() or 0

    average_ai = db.session.query(
        func.avg(Document.ai_score)
    ).filter_by(
        user_id=current_user.id
    ).scalar() or 0

    average_authenticity = db.session.query(
        func.avg(Document.authenticity_score)
    ).filter_by(
        user_id=current_user.id
    ).scalar() or 0

    recent_documents = Document.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Document.id.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        user=current_user,
        total_documents=total_documents,
        average_plagiarism=round(average_plagiarism,2),
        average_ai=round(average_ai,2),
        average_authenticity=round(average_authenticity,2),
        recent_documents=recent_documents
    )


# -----------------------------------
# Upload Document
# -----------------------------------

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():

    if request.method == "POST":

        # Check if a file was uploaded
        if "document" not in request.files:
            flash("No file selected.")
            return redirect(request.url)

        file = request.files["document"]

        if file.filename == "":
            flash("Please choose a file.")
            return redirect(request.url)

        if file and allowed_file(file.filename):

            # Secure filename
            filename = secure_filename(file.filename)

            # Create uploads folder if it doesn't exist
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

            # Save uploaded file
            filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )

            file.save(filepath)

            # -----------------------------------
            # STEP 1: Extract Text
            # -----------------------------------

            extracted_text = extract_text(filepath)

            # -----------------------------------
            # STEP 2: Preprocess Text
            # -----------------------------------

            processed_text = preprocess_text(extracted_text)

            # -----------------------------------
            # STEP 3: Read Existing Documents
            # -----------------------------------

            documents = Document.query.all()

            database_texts = []

            for doc in documents:

                if doc.processed_text:

                    database_texts.append(doc.processed_text)

            # -----------------------------------
            # STEP 4: Calculate Plagiarism
            # -----------------------------------

            plagiarism_score, matched_index = check_plagiarism(
                processed_text,
                database_texts
            )

            ai_score = detect_ai(extracted_text)

            grammar_errors, readability = grammar_check(extracted_text)

            authenticity = calculate_authenticity(
                plagiarism_score,
                ai_score,
                grammar_errors,
                readability
            )

            # -----------------------------------
            # STEP 5: Save Document
            # -----------------------------------

            new_document = Document(

                filename=filename,

                filepath=filepath,

                extracted_text=extracted_text,

                processed_text=processed_text,

                plagiarism_score=plagiarism_score,

                ai_score=ai_score,

                grammar_errors=grammar_errors,

                readability_score=readability,

                authenticity_score=authenticity,

                user_id=current_user.id

            )

            db.session.add(new_document)

            db.session.commit()

            # -----------------------------------
            # STEP 6: Show Result
            # -----------------------------------

            return render_template(

                "extracted.html",

                document=new_document

            )

        flash("Only PDF, DOCX and TXT files are allowed.")

    return render_template("upload.html")

@app.route("/history")
@login_required
def history():

    documents = Document.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Document.id.desc()
    ).all()

    return render_template(
        "history.html",
        documents=documents
    )

@app.route("/report/<int:id>")
@login_required
def report(id):

    document = Document.query.get_or_404(id)

    return render_template(
        "report.html",
        document=document
    )

@app.route("/delete/<int:id>")
@login_required
def delete(id):

    document = Document.query.get_or_404(id)

    if os.path.exists(document.filepath):
        os.remove(document.filepath)

    db.session.delete(document)
    db.session.commit()

    flash("Document deleted successfully.")

    return redirect("/history")
@app.route("/search")
@login_required
def search():

    keyword = request.args.get("keyword")

    documents = Document.query.filter(

        Document.filename.contains(keyword),

        Document.user_id == current_user.id

    ).all()

    return render_template(
        "history.html",
        documents=documents
    )
@app.route("/documents")
@login_required
def documents():

    docs = Document.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template(
        "history.html",
        documents=docs
    )

    
# -----------------------------------
# Download PDF Report
# -----------------------------------

@app.route("/download/<int:id>")
@login_required
def download_report(id):

    document = Document.query.get_or_404(id)

    pdf_path = generate_pdf(document)

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name=f"{document.filename}_Report.pdf"
    )

@app.route("/admin")
@login_required
def admin():

    total_users = User.query.count()

    total_documents = Document.query.count()

    avg_plagiarism = db.session.query(
        func.avg(Document.plagiarism_score)
    ).scalar()

    avg_ai = db.session.query(
        func.avg(Document.ai_score)
    ).scalar()

    avg_auth = db.session.query(
        func.avg(Document.authenticity_score)
    ).scalar()

    best_document = Document.query.order_by(
        Document.authenticity_score.desc()
    ).first()

    worst_document = Document.query.order_by(
        Document.authenticity_score.asc()
    ).first()

    recent_documents = Document.query.order_by(
        Document.id.desc()
    ).limit(5).all()

    return render_template(

        "admin.html",

        total_users=total_users,

        total_documents=total_documents,

        avg_plagiarism=avg_plagiarism,

        avg_ai=avg_ai,

        avg_auth=avg_auth,

        best_document=best_document,

        worst_document=worst_document,

        recent_documents=recent_documents

    )
# -----------------------------------
# Logout
# -----------------------------------

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("Logged out successfully.")

    return redirect("/")


# -----------------------------------
# Run Application
# -----------------------------------

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)