from flask import request, session
from flask_restful import Resource
from sqlalchemy.exc import IntegrityError

from config import api, app, db
from models import Note, User
from schemas import UserSchema

user_schema = UserSchema()

MIN_PASSWORD_LENGTH = 8

def current_user():
    """Return the logged-in User from the session cookie, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)

class Signup(Resource):
    def post(self):
        data = request.get_json(silent=True) or {}
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")
        confirmation = data.get("password_confirmation")

        errors = []
        if not username:
            errors.append("Username is required.")
        elif User.query.filter_by(username=username).first():
            errors.append("Username is already taken.")
        if len(password) < MIN_PASSWORD_LENGTH:
            errors.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if password != confirmation:
            errors.append("Password and confirmation do not match.")
        if errors:
            return {"errors": errors}, 422

        user = User(username=username)
        user.password_hash = password

        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return {"errors": ["Username is already taken."]}, 422

        session["user_id"] = user.id
        return user_schema.dump(user), 201


class Login(Resource):
    def post(self):
        data = request.get_json(silent=True) or {}
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")

        user = User.query.filter_by(username=username).first()
        # One generic message so attackers can't tell which half was wrong.
        if not user or not user.authenticate(password):
            return {"errors": ["Invalid username or password."]}, 401

        session["user_id"] = user.id
        return user_schema.dump(user), 200


class Logout(Resource):
    def delete(self):
        session.pop("user_id", None)
        return {}, 204


class CheckSession(Resource):
    def get(self):
        user = current_user()
        if not user:
            session.pop("user_id", None)  
            return {"errors": ["Unauthorized. Please log in."]}, 401
        return user_schema.dump(user), 200


api.add_resource(Signup, "/signup")
api.add_resource(Login, "/login")
api.add_resource(Logout, "/logout")
api.add_resource(CheckSession, "/check_session")

if __name__ == "__main__":
    app.run(port=5555, debug=True)