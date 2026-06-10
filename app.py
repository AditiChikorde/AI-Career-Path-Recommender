import datetime
import io
import os
import re
import secrets
import smtplib
from email.mime.text import MIMEText
from textwrap import wrap

from bson.objectid import ObjectId
from flask import Flask, jsonify, redirect, render_template, request, send_file, session, url_for
from flask_cors import CORS
from pymongo import MongoClient
from werkzeug.security import check_password_hash, generate_password_hash

from ml.recommendation import (
    analyze_skill_gap,
    recommend_career,
    reference_seed_payload,
    suggest_learning_path,
)


app = Flask(__name__)
CORS(app, supports_credentials=True)
app.secret_key = os.getenv("SECRET_KEY", "dev-change-this-secret-key")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("FLASK_ENV") == "production",
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


try:
    mongo_uri = os.getenv("MONGO_URI")
    if not mongo_uri:
        # Fallback for development if not in .env, but warn in output
        mongo_uri = "mongodb+srv://cluster1:bFidx3onWNnBYZMy@cluster1.cis0uvs.mongodb.net/"
        print("WARNING: Using hardcoded MONGO_URI fallback.")
    
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    db = client[os.getenv("MONGO_DB", "ai_career_path")]
    users_collection = db["users"]
    profiles_collection = db["user_profiles"]
    assessments_collection = db["user_assessments"]
    recommendations_collection = db["career_recommendations"]
    progress_collection = db["user_progress"]
    feedback_collection = db["feedback"]
    careers_collection = db["careers"]
    questions_collection = db["assessment_questions"]
    resources_collection = db["learning_resources"]
    projects_collection = db["project_suggestions"]
    password_resets_collection = db["password_resets"]
    print("MongoDB connected.")
except Exception as e:
    print(f"MongoDB connection FAILED: {e}")
    db = None
    users_collection = None
    profiles_collection = None
    assessments_collection = None
    recommendations_collection = None
    progress_collection = None
    feedback_collection = None
    careers_collection = None
    questions_collection = None
    resources_collection = None
    projects_collection = None
    password_resets_collection = None


def db_ok():
    return users_collection is not None


def utcnow():
    return datetime.datetime.now(datetime.UTC)


def serialize_doc(doc):
    if not doc:
        return doc
    result = {}
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime.datetime):
            result[key] = value.isoformat()
        elif isinstance(value, list):
            result[key] = [serialize_doc(item) if isinstance(item, dict) else item for item in value]
        elif isinstance(value, dict):
            result[key] = serialize_doc(value)
        else:
            result[key] = value
    return result


def validate_email(email):
    return bool(EMAIL_RE.match(email or ""))


def validate_password(password):
    if len(password or "") < 8:
        return "Password must be at least 8 characters long"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must include at least one letter and one number"
    return None


def get_current_user_id():
    return session.get("user_id")


def get_user_status(user_id):
    user = users_collection.find_one({"_id": ObjectId(user_id)})
    profile = profiles_collection.find_one({"user_id": ObjectId(user_id)})
    recommendation = recommendations_collection.find_one({"user_id": ObjectId(user_id), "active": True})
    return {
        "profile_completed": bool(profile or (user and user.get("profile_completed"))),
        "assessment_completed": bool(recommendation or (user and user.get("assessment_completed"))),
    }


def load_profile(user_id):
    oid = ObjectId(user_id)
    profile = profiles_collection.find_one({"user_id": oid})
    if profile:
        return profile

    user = users_collection.find_one({"_id": oid})
    if not user:
        return None
    legacy_profile = {
        "user_id": oid,
        "education": user.get("education", {}),
        "experience": user.get("experience", {}),
        "industries": user.get("industries", []),
        "skills": user.get("skills", []),
        "interests": user.get("interests", []),
        "created_at": user.get("created_at", utcnow()),
        "updated_at": utcnow(),
    }
    if any(legacy_profile.get(key) for key in ["education", "experience", "industries", "skills", "interests"]):
        profiles_collection.update_one({"user_id": oid}, {"$set": legacy_profile}, upsert=True)
        return profiles_collection.find_one({"user_id": oid})
    return legacy_profile


def seed_reference_data():
    if not db_ok():
        return
    payload = reference_seed_payload()
    seed_map = {
        "careers": (careers_collection, "slug"),
        "assessment_questions": (questions_collection, "qid"),
        "learning_resources": (resources_collection, "name"),
        "project_suggestions": (projects_collection, "title"),
    }
    for key, (collection, unique_key) in seed_map.items():
        for item in payload[key]:
            doc = {**item, "seeded": True, "updated_at": utcnow()}
            collection.update_one({unique_key: item[unique_key]}, {"$set": doc}, upsert=True)

    users_collection.create_index("email", unique=True)
    profiles_collection.create_index("user_id", unique=True)
    recommendations_collection.create_index([("user_id", 1), ("active", 1)])
    assessments_collection.create_index([("user_id", 1), ("created_at", -1)])
    progress_collection.create_index("user_id", unique=True)
    password_resets_collection.create_index("token", unique=True)


seed_reference_data()


def send_otp_email(target_email, otp):
    """
    Sends a simple OTP email using Python's smtplib.
    Note: For Gmail, you'll need an 'App Password'.
    """
    sender_email = os.getenv("SMTP_EMAIL", "your-email@gmail.com")
    sender_password = os.getenv("SMTP_PASSWORD", "your-app-password")
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", 587))

    subject = "Your Password Reset OTP"
    body = f"Hello,\n\nYour OTP for password reset is: {otp}\n\nThis OTP is valid for 1 minute.\n\nIf you did not request this, please ignore this email."

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = target_email

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"[send_otp_email] ERROR: {e}")
        return False


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
@app.route("/register")
def login_page():
    if "user_id" in session:
        return redirect(url_for("profile_page"))
    return render_template("login.html")


@app.route("/profile")
def profile_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))
    return render_template("profile.html")


@app.route("/assessment")
def assessment_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))
    return render_template("assessment.html")


@app.route("/dashboard")
def dashboard_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))
    return render_template("dashboard.html")


@app.route("/feedback")
def feedback_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))
    return render_template("feedback.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/api/register", methods=["POST"])
def register():
    try:
        if not db_ok():
            return jsonify({"error": "Database unavailable"}), 503

        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        if not name or not email or not password:
            return jsonify({"error": "Name, email and password are required"}), 400
        if not validate_email(email):
            return jsonify({"error": "Please enter a valid email address"}), 400
        password_error = validate_password(password)
        if password_error:
            return jsonify({"error": password_error}), 400
        if users_collection.find_one({"email": email}):
            return jsonify({"error": "An account with this email already exists"}), 409

        result = users_collection.insert_one({
            "name": name,
            "email": email,
            "password": generate_password_hash(password),
            "profile_completed": False,
            "assessment_completed": False,
            "created_at": utcnow(),
            "updated_at": utcnow(),
        })

        session.clear()
        session["user_id"] = str(result.inserted_id)
        session["name"] = name

        return jsonify({
            "message": "Account created successfully. Redirecting to profile.",
            "user": {
                "id": str(result.inserted_id),
                "name": name,
                "email": email,
                "profile_completed": False,
                "assessment_completed": False,
            },
        }), 201
    except Exception as e:
        print(f"[register] ERROR: {e}")
        return jsonify({"error": "Server error during registration"}), 500


@app.route("/api/login", methods=["POST"])
def login():
    try:
        if not db_ok():
            return jsonify({"error": "Database unavailable"}), 503

        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400
        if not validate_email(email):
            return jsonify({"error": "Please enter a valid email address"}), 400

        user = users_collection.find_one({"email": email})
        if not user or not check_password_hash(user.get("password", ""), password):
            return jsonify({"error": "Invalid email or password"}), 401

        session.clear()
        session["user_id"] = str(user["_id"])
        session["name"] = user.get("name", "User")
        status = get_user_status(str(user["_id"]))

        users_collection.update_one({"_id": user["_id"]}, {"$set": {"last_login_at": utcnow()}})
        return jsonify({
            "message": "Login successful",
            "user": {
                "id": str(user["_id"]),
                "name": user.get("name", "User"),
                "email": user.get("email", ""),
                **status,
            },
        }), 200
    except Exception as e:
        print(f"[login] ERROR: {e}")
        return jsonify({"error": "Server error during login"}), 500


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"}), 200


@app.route("/api/password-reset/request", methods=["POST"])
def request_password_reset():
    try:
        if not db_ok():
            return jsonify({"error": "Database unavailable"}), 503
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        if not validate_email(email):
            return jsonify({"error": "Please enter a valid email address"}), 400

        user = users_collection.find_one({"email": email})
        if not user:
            return jsonify({"error": "No account found with this email"}), 404

        # Generate a 6-digit OTP
        otp = str(secrets.randbelow(900000) + 100000)
        
        # Store OTP with 1 minute expiry
        password_resets_collection.update_one(
            {"email": email},
            {"$set": {
                "user_id": user["_id"],
                "email": email,
                "otp": otp,
                "used": False,
                "created_at": utcnow(),
                "expires_at": utcnow() + datetime.timedelta(minutes=1),
            }},
            upsert=True
        )

        # Send email via simple Python SMTP
        email_sent = send_otp_email(email, otp)

        return jsonify({
            "message": "OTP has been sent to your email." if email_sent else "OTP generated (Email delivery failed, see logs).",
            "otp": otp if not email_sent else None, # Return OTP in response only if email fails (for testing)
            "email": email,
            "demo_mode": not email_sent
        }), 200
    except Exception as e:
        print(f"[password-reset-request] ERROR: {e}")
        return jsonify({"error": "Server error requesting password reset"}), 500


@app.route("/api/password-reset/verify", methods=["POST"])
def verify_password_reset_otp():
    try:
        if not db_ok():
            return jsonify({"error": "Database unavailable"}), 503
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        otp = (data.get("otp") or "").strip()

        reset = password_resets_collection.find_one({
            "email": email,
            "otp": otp,
            "used": False,
            "expires_at": {"$gt": utcnow()},
        })
        
        if not reset:
            return jsonify({"error": "Invalid or expired OTP"}), 400

        return jsonify({"message": "OTP verified successfully"}), 200
    except Exception as e:
        print(f"[password-reset-verify] ERROR: {e}")
        return jsonify({"error": "Server error verifying OTP"}), 500


@app.route("/api/password-reset/confirm", methods=["POST"])
def confirm_password_reset():
    try:
        if not db_ok():
            return jsonify({"error": "Database unavailable"}), 503
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        otp = (data.get("otp") or "").strip()
        password = data.get("password") or ""
        
        password_error = validate_password(password)
        if password_error:
            return jsonify({"error": password_error}), 400

        reset = password_resets_collection.find_one({
            "email": email,
            "otp": otp,
            "used": False,
            "expires_at": {"$gt": utcnow()},
        })
        
        if not reset:
            return jsonify({"error": "Invalid or expired OTP"}), 400

        users_collection.update_one(
            {"_id": reset["user_id"]},
            {"$set": {"password": generate_password_hash(password), "updated_at": utcnow()}},
        )
        password_resets_collection.update_one({"_id": reset["_id"]}, {"$set": {"used": True, "used_at": utcnow()}})
        
        return jsonify({"message": "Password updated successfully! You can now log in."}), 200
    except Exception as e:
        print(f"[password-reset-confirm] ERROR: {e}")
        return jsonify({"error": "Server error resetting password"}), 500


@app.route("/api/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        uid = ObjectId(session["user_id"])
        if request.method == "GET":
            user = users_collection.find_one({"_id": uid})
            profile_doc = load_profile(session["user_id"])
            if not user:
                return jsonify({"error": "User not found"}), 404
            return jsonify({
                "_id": str(user["_id"]),
                "name": user.get("name", ""),
                "email": user.get("email", ""),
                **serialize_doc(profile_doc or {}),
            }), 200

        data = request.get_json(silent=True) or {}
        education = data.get("education") or {}
        experience = data.get("experience") or {}
        skills = [skill.strip() for skill in data.get("skills", []) if skill and skill.strip()]
        interests = [item.strip() for item in data.get("interests", []) if item and item.strip()]
        industries = [item.strip() for item in data.get("industries", []) if item and item.strip()]

        if not education.get("degree") or not education.get("field"):
            return jsonify({"error": "Education degree and field are required"}), 400
        if not experience.get("role"):
            return jsonify({"error": "Current status is required"}), 400
        if experience.get("role") == "Student":
            experience["years"] = "none"
        elif not experience.get("years"):
            return jsonify({"error": "Professional experience is required"}), 400
        if not skills:
            return jsonify({"error": "Please add at least one skill"}), 400
        if not interests:
            return jsonify({"error": "Please select at least one career interest"}), 400
        profiles_collection.update_one(
            {"user_id": uid},
            {"$set": {
                "user_id": uid,
                "education": education,
                "experience": experience,
                "industries": industries,
                "skills": skills,
                "interests": interests,
                "updated_at": utcnow(),
            }, "$setOnInsert": {"created_at": utcnow()}},
            upsert=True,
        )
        users_collection.update_one(
            {"_id": uid},
            {"$set": {"profile_completed": True, "assessment_completed": False, "updated_at": utcnow()}},
        )
        recommendations_collection.update_many({"user_id": uid}, {"$set": {"active": False}})
        return jsonify({"message": "Profile saved. Your adaptive assessment is ready."}), 200
    except Exception as e:
        print(f"[profile] ERROR: {e}")
        return jsonify({"error": "Server error in profile operation"}), 500


@app.route("/api/assessment/questions", methods=["GET"])
def get_questions():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        profile_doc = load_profile(session["user_id"]) or {}
        interests = profile_doc.get("interests", [])
        industries = profile_doc.get("industries", [])
        experience_years = profile_doc.get("experience", {}).get("years", "")
        all_questions = list(questions_collection.find({}, {"_id": 0}).sort([("level", 1), ("category", 1)]))
        questions = []
        for question in all_questions:
            tracks = question.get("tracks", [])
            question_industries = question.get("industries", [])
            level = question.get("level")
            track_match = bool(set(tracks) & set(interests))
            industry_match = bool(set(question_industries) & set(industries))
            universal_foundation = level == "foundation" and not tracks and not question_industries
            relevant_foundation = level == "foundation" and track_match
            senior_match = level == "senior" and experience_years in ["3-5", "5+"] and (track_match or not tracks)

            if level == "senior":
                include_question = senior_match
            elif level == "foundation":
                include_question = universal_foundation or relevant_foundation
            else:
                include_question = track_match or (industry_match and (track_match or not tracks))

            if include_question:
                questions.append(question)

        if not questions:
            questions = [q for q in all_questions if q.get("level") == "foundation" and not q.get("tracks")]

        # Keep the assessment focused: universal intake + chosen path + chosen industry.
        seen = set()
        focused = []
        for question in questions:
            if question["qid"] in seen:
                continue
            seen.add(question["qid"])
            focused.append(question)
            if len(focused) >= 12:
                break
        return jsonify(focused), 200
    except Exception as e:
        print(f"[get_questions] ERROR: {e}")
        return jsonify({"error": "Server error loading questions"}), 500


@app.route("/api/assessment/submit", methods=["POST"])
def submit_assessment():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        uid = ObjectId(session["user_id"])
        data = request.get_json(silent=True) or {}
        responses = data.get("responses") or data.get("scores") or {}
        if not responses:
            return jsonify({"error": "Assessment responses are required"}), 400

        profile_doc = load_profile(session["user_id"])
        if not profile_doc:
            return jsonify({"error": "Complete your profile first"}), 400

        careers = list(careers_collection.find({}, {"_id": 0}))
        questions = list(questions_collection.find({}, {"_id": 0}))
        resources = list(resources_collection.find({}, {"_id": 0}))
        projects = list(projects_collection.find({}, {"_id": 0}))
        progress_doc = progress_collection.find_one({"user_id": uid}) or {}

        recommendation = recommend_career(profile_doc, responses, careers, questions)
        target_career = recommendation["career"]
        gaps = analyze_skill_gap(profile_doc.get("skills", []), target_career)
        path_bundle = suggest_learning_path(gaps, resources, projects, progress_doc)

        assessment_doc = {
            "user_id": uid,
            "responses": recommendation["normalized_responses"],
            "category_scores": recommendation["category_scores"],
            "created_at": utcnow(),
        }
        assessment_result = assessments_collection.insert_one(assessment_doc)

        recommendations_collection.update_many({"user_id": uid}, {"$set": {"active": False}})
        recommendations_collection.insert_one({
            "user_id": uid,
            "assessment_id": assessment_result.inserted_id,
            "active": True,
            "career_recommendation": recommendation,
            "skill_gaps": gaps,
            "learning_path": path_bundle["learning_path"],
            "project_suggestions": path_bundle["project_suggestions"],
            "progress_percent": path_bundle["progress_percent"],
            "created_at": utcnow(),
        })
        progress_collection.update_one(
            {"user_id": uid},
            {"$setOnInsert": {
                "user_id": uid,
                "completed_skills": [],
                "completed_resources": [],
                "completed_projects": [],
                "created_at": utcnow(),
            }, "$set": {"updated_at": utcnow()}},
            upsert=True,
        )
        users_collection.update_one(
            {"_id": uid},
            {"$set": {"assessment_completed": True, "updated_at": utcnow()}},
        )
        return jsonify({"message": "Assessment submitted. Your professional roadmap is ready."}), 200
    except Exception as e:
        print(f"[submit_assessment] ERROR: {e}")
        return jsonify({"error": "Server error during assessment submission"}), 500


@app.route("/api/dashboard", methods=["GET"])
def get_dashboard_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        uid = ObjectId(session["user_id"])
        user = users_collection.find_one({"_id": uid})
        profile_doc = load_profile(session["user_id"]) or {}
        recommendation_doc = recommendations_collection.find_one({"user_id": uid, "active": True})
        progress_doc = progress_collection.find_one({"user_id": uid}) or {}
        if not user:
            return jsonify({"error": "User not found"}), 404

        recommendation = recommendation_doc.get("career_recommendation") if recommendation_doc else None
        learning_path = recommendation_doc.get("learning_path", []) if recommendation_doc else []
        project_suggestions = recommendation_doc.get("project_suggestions", []) if recommendation_doc else []

        completed_resources = set(progress_doc.get("completed_resources", []))
        completed_projects = set(progress_doc.get("completed_projects", []))
        for item in learning_path:
            item["completed"] = item.get("id") in completed_resources
        for item in project_suggestions:
            item["completed"] = item.get("id") in completed_projects

        total_items = len(learning_path) + len(project_suggestions)
        completed_count = sum(1 for item in learning_path if item.get("completed")) + sum(1 for item in project_suggestions if item.get("completed"))
        progress_percent = round((completed_count / total_items) * 100, 2) if total_items else 0

        return jsonify({
            "name": user.get("name", "User"),
            "email": user.get("email", ""),
            "profile_completed": bool(profile_doc and profile_doc.get("skills")),
            "assessment_completed": bool(recommendation_doc),
            "profile": serialize_doc(profile_doc),
            "skills": profile_doc.get("skills", []),
            "career_recommendation": recommendation,
            "skill_gaps": recommendation_doc.get("skill_gaps", []) if recommendation_doc else [],
            "learning_path": learning_path,
            "project_suggestions": project_suggestions,
            "progress": {
                "percent": progress_percent,
                "completed_count": completed_count,
                "total_items": total_items,
                "completed_skills": progress_doc.get("completed_skills", []),
            },
        }), 200
    except Exception as e:
        print(f"[dashboard] ERROR: {e}")
        return jsonify({"error": "Server error loading dashboard"}), 500


@app.route("/api/progress", methods=["POST"])
def update_progress():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        uid = ObjectId(session["user_id"])
        data = request.get_json(silent=True) or {}
        item_type = data.get("type")
        item_id = data.get("id")
        completed = bool(data.get("completed"))
        field_map = {
            "resource": "completed_resources",
            "project": "completed_projects",
            "skill": "completed_skills",
        }
        field = field_map.get(item_type)
        if not field or not item_id:
            return jsonify({"error": "Invalid progress item"}), 400

        operation = "$addToSet" if completed else "$pull"
        progress_collection.update_one(
            {"user_id": uid},
            {
                operation: {field: item_id},
                "$set": {"updated_at": utcnow()},
                "$setOnInsert": {
                    "user_id": uid,
                    "created_at": utcnow(),
                },
            },
            upsert=True,
        )
        return jsonify({"message": "Progress updated"}), 200
    except Exception as e:
        print(f"[progress] ERROR: {e}")
        return jsonify({"error": "Server error updating progress"}), 500


@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        data = request.get_json(silent=True) or {}
        rating = int(data.get("rating", 0))
        if rating < 1 or rating > 5:
            return jsonify({"error": "Rating must be between 1 and 5"}), 400
        feedback_collection.insert_one({
            "user_id": ObjectId(session["user_id"]),
            "rating": rating,
            "comments": (data.get("comments") or "").strip(),
            "created_at": utcnow(),
        })
        return jsonify({"message": "Thank you for your feedback."}), 200
    except Exception as e:
        print(f"[feedback] ERROR: {e}")
        return jsonify({"error": "Server error submitting feedback"}), 500


def pdf_escape(text):
    return str(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_simple_pdf(title, lines):
    y = 780
    content = ["BT", "/F1 18 Tf", f"1 0 0 1 60 {y} Tm", f"({pdf_escape(title)}) Tj"]
    y -= 30
    content.extend(["/F1 10 Tf"])
    stopped = False
    for raw_line in lines:
        if stopped:
            break
        if raw_line == "":
            y -= 12
            continue
        for line in wrap(str(raw_line), width=92) or [""]:
            if y < 60:
                content.append("1 0 0 1 60 50 Tm (Report truncated. Download again after reducing roadmap items.) Tj")
                stopped = True
                break
            content.append(f"1 0 0 1 60 {y} Tm ({pdf_escape(line)}) Tj")
            y -= 14
    content.append("ET")
    stream = "\n".join(content).encode("utf-8")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    pdf = [b"%PDF-1.4\n"]
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(sum(len(part) for part in pdf))
        pdf.append(f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref_offset = sum(len(part) for part in pdf)
    xref = [b"xref\n", f"0 {len(objects) + 1}\n".encode("ascii"), b"0000000000 65535 f \n"]
    for offset in offsets:
        xref.append(f"{offset:010d} 00000 n \n".encode("ascii"))
    trailer = f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode("ascii")
    pdf.extend(xref)
    pdf.append(trailer)
    return b"".join(pdf)


@app.route("/api/report/download", methods=["GET"])
def download_report():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        uid = ObjectId(session["user_id"])
        user = users_collection.find_one({"_id": uid})
        profile_doc = load_profile(session["user_id"]) or {}
        recommendation_doc = recommendations_collection.find_one({"user_id": uid, "active": True})
        if not user or not recommendation_doc:
            return jsonify({"error": "Roadmap not found"}), 404

        rec = recommendation_doc["career_recommendation"]
        career = rec.get("career", {})
        lines = [
            f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"Primary recommendation: {rec.get('primary_recommendation')}",
            f"Confidence score: {rec.get('confidence_score')}%",
            f"Model used: {rec.get('model_used', 'Recommendation scoring')}",
            f"Career level: {career.get('level', 'N/A')}",
            f"Career description: {career.get('description', '')}",
            f"Day-to-day work: {career.get('day_to_day', '')}",
            "",
            "Score breakdown:",
        ]
        for key, value in rec.get("score_breakdown", {}).items():
            lines.append(f"- {key.title()}: {value}")
        lines.extend(["", "Missing skills:"])
        for skill in recommendation_doc.get("skill_gaps", []):
            lines.append(f"- {skill}")
        lines.extend(["", "Recommended courses and certifications:"])
        for item in recommendation_doc.get("learning_path", []):
            lines.append(f"- {item.get('name')} | {item.get('platform')} | {item.get('type')} | {item.get('duration')}")
        lines.extend(["", "Portfolio project suggestions:"])
        for item in recommendation_doc.get("project_suggestions", []):
            lines.append(f"- {item.get('title')} ({item.get('difficulty')}): {item.get('description')}")

        pdf_bytes = build_simple_pdf(f"AI Career Roadmap - {user.get('name', 'User')}", lines)
        buffer = io.BytesIO(pdf_bytes)
        buffer.seek(0)
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", user.get("name", "User"))
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"Career_Roadmap_{safe_name}.pdf",
            mimetype="application/pdf",
        )
    except Exception as e:
        print(f"[download_report] ERROR: {e}")
        return jsonify({"error": "Server error generating report"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000, host="0.0.0.0")
