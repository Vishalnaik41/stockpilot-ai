from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token
from app.models import db, User
from app.utils.auth import auth_required, hash_password, verify_password
from app.utils.validators import validate_email_address, validate_password_strength

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    company_name = (data.get("company_name") or "My Business").strip()
    email_raw = data.get("email") or ""
    password = data.get("password") or ""

    if not name or len(name) < 2:
        return jsonify({"error": "Name must be at least 2 characters"}), 400

    email, err = validate_email_address(email_raw)
    if err:
        return jsonify({"error": f"Invalid email: {err}"}), 400

    pw_err = validate_password_strength(password)
    if pw_err:
        return jsonify({"error": pw_err}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists"}), 409

    user = User(
        name=name,
        email=email,
        company_name=company_name,
        password_hash=hash_password(password),
        role="owner",
    )
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": token, "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email_raw = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email_raw or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email_raw).first()
    if not user or not verify_password(password, user.password_hash):
        return jsonify({"error": "Invalid email or password"}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": token, "user": user.to_dict()}), 200


@auth_bp.route("/me", methods=["GET"])
@auth_required
def me(user):
    return jsonify({"user": user.to_dict()}), 200
