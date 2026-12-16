from flask import g, request, session
from flask_restful import Resource
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from auth import current_user, login_required
from config import api, app, db
from models import Note, User
from schemas import NoteSchema, UserSchema

user_schema = UserSchema()
note_schema = NoteSchema()
notes_schema = NoteSchema(many=True)

MIN_PASSWORD_LENGTH = 8
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50

def format_errors(messages):
    """Flatten marshmallow's {field: [messages]} into a list of strings for the client."""
    return [f"{field}: {msg}" for field, msgs in messages.items() for msg in msgs]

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
        user.password_hash = password  # setter hashes with bcrypt

        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            # Two signups with the same name can race past the check above.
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

class NotesIndex(Resource):
    method_decorators = [login_required]

    def get(self):
        page = max(request.args.get("page", 1, type=int), 1)
        per_page = request.args.get("per_page", DEFAULT_PER_PAGE, type=int)
        per_page = min(max(per_page, 1), MAX_PER_PAGE)

        # Only the logged-in user's notes, newest first.
        pagination = (
            Note.query.filter_by(user_id=g.user.id)
            .order_by(Note.created_at.desc(), Note.id.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )

        return {
            "items": notes_schema.dump(pagination.items),
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        }, 200

    def post(self):
        try:
            data = note_schema.load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return {"errors": format_errors(err.messages)}, 422

        try:
            note = Note(title=data["title"], content=data["content"], user_id=g.user.id)
        except ValueError as err:  # blank-after-trimming, from the model validator
            return {"errors": [str(err)]}, 422

        db.session.add(note)
        db.session.commit()
        return note_schema.dump(note), 201

class NoteDetail(Resource):
    method_decorators = [login_required]

    def _get_owned_note(self, note_id):
        """Look up a note only among the current user's notes.

        Another user's note returns None, so the API answers 404 and does not
        reveal that the note exists.
        """
        return Note.query.filter_by(id=note_id, user_id=g.user.id).first()

    def patch(self, note_id):
        note = self._get_owned_note(note_id)
        if not note:
            return {"errors": ["Note not found."]}, 404

        try:
            data = note_schema.load(request.get_json(silent=True) or {}, partial=True)
        except ValidationError as err:
            return {"errors": format_errors(err.messages)}, 422
        if not data:
            return {"errors": ["Provide a title or content to update."]}, 422

        try:
            for field, value in data.items():
                setattr(note, field, value)
        except ValueError as err:
            db.session.rollback()
            return {"errors": [str(err)]}, 422

        db.session.commit()
        return note_schema.dump(note), 200

    def delete(self, note_id):
        note = self._get_owned_note(note_id)
        if not note:
            return {"errors": ["Note not found."]}, 404

        db.session.delete(note)
        db.session.commit()
        return {}, 204

api.add_resource(Signup, "/signup")
api.add_resource(Login, "/login")
api.add_resource(Logout, "/logout")
api.add_resource(CheckSession, "/check_session")
api.add_resource(NotesIndex, "/notes")
api.add_resource(NoteDetail, "/notes/<int:note_id>")

if __name__ == "__main__":
    app.run(port=5555, debug=True)