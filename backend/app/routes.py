from __future__ import annotations

import os
import tempfile

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from .models import Question, QuestionAttempt, TutoringSession, User, db
from .services import LLMService, PDFQuestionExtractor


auth_bp = Blueprint("auth", __name__)
tutoring_bp = Blueprint("tutoring", __name__)
dashboard_bp = Blueprint("dashboard", __name__)


def _user_id() -> int:
    return int(get_jwt_identity())


@auth_bp.post("/signup")
def signup():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "email and password are required"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email already registered"}), 409

    user = User(email=email, password_hash=generate_password_hash(password))
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "user created"}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "invalid credentials"}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": token}), 200


@tutoring_bp.get("/sessions")
@jwt_required()
def list_sessions():
    sessions = TutoringSession.query.filter_by(user_id=_user_id()).order_by(TutoringSession.created_at.desc()).all()
    payload = [
        {
            "id": s.id,
            "subject": s.subject,
            "selected_topics": s.selected_topics.split("\n") if s.selected_topics else [],
            "created_at": s.created_at.isoformat(),
            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            "question_count": len(s.questions),
        }
        for s in sessions
    ]
    return jsonify(payload), 200


@tutoring_bp.post("/sessions")
@jwt_required()
def create_session():
    data = request.get_json() or {}
    subject = (data.get("subject") or "").strip()
    if not subject:
        return jsonify({"error": "subject is required"}), 400

    session = TutoringSession(user_id=_user_id(), subject=subject)
    db.session.add(session)
    db.session.commit()
    return jsonify({"id": session.id, "subject": session.subject}), 201


@tutoring_bp.post("/sessions/<int:session_id>/syllabus")
@jwt_required()
def build_syllabus(session_id: int):
    session = TutoringSession.query.filter_by(id=session_id, user_id=_user_id()).first_or_404()
    syllabus = LLMService.generate_syllabus(session.subject)
    return jsonify({"session_id": session_id, "subject": session.subject, "syllabus": syllabus}), 200


@tutoring_bp.post("/sessions/<int:session_id>/questions/generate")
@jwt_required()
def generate_questions(session_id: int):
    session = TutoringSession.query.filter_by(id=session_id, user_id=_user_id()).first_or_404()
    data = request.get_json() or {}
    topics = data.get("topics") or []
    if not isinstance(topics, list) or any(not isinstance(t, str) for t in topics):
        return jsonify({"error": "topics must be a string array"}), 400

    session.selected_topics = "\n".join(topics)
    generated = LLMService.generate_questions(session.subject, topics, minimum=max(10, int(data.get("minimum", 10))))

    for item in generated:
        db.session.add(
            Question(
                session_id=session.id,
                source="llm",
                topic=item.topic,
                prompt=item.prompt,
                correct_answer=item.answer,
            )
        )

    db.session.commit()
    return jsonify({"message": "questions generated", "count": len(generated)}), 201


@tutoring_bp.post("/sessions/<int:session_id>/questions/upload-pdf")
@jwt_required()
def upload_pdf_questions(session_id: int):
    session = TutoringSession.query.filter_by(id=session_id, user_id=_user_id()).first_or_404()
    if "file" not in request.files:
        return jsonify({"error": "missing file"}), 400

    file = request.files["file"]
    topic = request.form.get("topic", f"{session.subject}: Uploaded Questions")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        extracted = PDFQuestionExtractor.extract_questions(tmp_path, topic)
        for q in extracted:
            db.session.add(
                Question(
                    session_id=session.id,
                    source="pdf",
                    topic=q.topic,
                    prompt=q.prompt,
                    correct_answer=q.answer,
                )
            )
        db.session.commit()
    finally:
        os.remove(tmp_path)

    return jsonify({"message": "pdf processed", "count": len(extracted)}), 201


@tutoring_bp.get("/sessions/<int:session_id>/questions")
@jwt_required()
def list_questions(session_id: int):
    session = TutoringSession.query.filter_by(id=session_id, user_id=_user_id()).first_or_404()
    questions = [
        {
            "id": q.id,
            "topic": q.topic,
            "source": q.source,
            "prompt": q.prompt,
        }
        for q in session.questions
    ]
    return jsonify(questions), 200


@tutoring_bp.post("/questions/<int:question_id>/answer")
@jwt_required()
def submit_answer(question_id: int):
    question = Question.query.join(TutoringSession).filter(
        Question.id == question_id,
        TutoringSession.user_id == _user_id(),
    ).first_or_404()

    data = request.get_json() or {}
    submitted_answer = (data.get("answer") or "").strip()
    if not submitted_answer:
        return jsonify({"error": "answer is required"}), 400

    normalized_submission = submitted_answer.casefold()
    normalized_correct = question.correct_answer.casefold()
    is_correct = normalized_submission in normalized_correct or normalized_correct in normalized_submission

    previous_attempts = QuestionAttempt.query.filter_by(question_id=question.id, user_id=_user_id()).count()
    hint = None
    if not is_correct:
        hint = LLMService.generate_hint(question.prompt, question.correct_answer, submitted_answer, previous_attempts + 1)

    attempt = QuestionAttempt(
        question_id=question.id,
        user_id=_user_id(),
        attempt_number=previous_attempts + 1,
        submitted_answer=submitted_answer,
        is_correct=is_correct,
        hint=hint,
    )
    db.session.add(attempt)
    db.session.commit()

    return jsonify({"is_correct": is_correct, "hint": hint}), 200


@tutoring_bp.post("/questions/<int:question_id>/hint")
@jwt_required()
def request_hint(question_id: int):
    question = Question.query.join(TutoringSession).filter(
        Question.id == question_id,
        TutoringSession.user_id == _user_id(),
    ).first_or_404()

    data = request.get_json() or {}
    user_answer = data.get("answer", "")
    hint_count = QuestionAttempt.query.filter_by(question_id=question.id, user_id=_user_id(), is_correct=False).count() + 1
    hint = LLMService.generate_hint(question.prompt, question.correct_answer, user_answer, hint_count)
    return jsonify({"hint": hint, "hint_count": hint_count}), 200


@dashboard_bp.get("")
@jwt_required()
def dashboard_metrics():
    user_id = _user_id()
    sessions = TutoringSession.query.filter_by(user_id=user_id).all()
    attempts = QuestionAttempt.query.filter_by(user_id=user_id).all()

    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.is_correct)
    subject_breakdown = {}

    for session in sessions:
        subject_breakdown.setdefault(session.subject, {"questions": 0, "correct": 0, "attempts": 0})
        subject_breakdown[session.subject]["questions"] += len(session.questions)

    question_to_subject = {q.id: q.session.subject for session in sessions for q in session.questions}
    for attempt in attempts:
        subject = question_to_subject.get(attempt.question_id)
        if not subject:
            continue
        subject_breakdown[subject]["attempts"] += 1
        if attempt.is_correct:
            subject_breakdown[subject]["correct"] += 1

    return (
        jsonify(
            {
                "total_sessions": len(sessions),
                "total_attempts": total_attempts,
                "correct_attempts": correct_attempts,
                "accuracy": (correct_attempts / total_attempts) if total_attempts else 0.0,
                "subject_breakdown": subject_breakdown,
            }
        ),
        200,
    )
