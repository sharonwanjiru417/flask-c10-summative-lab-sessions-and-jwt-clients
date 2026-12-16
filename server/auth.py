from functools import wraps

from flask import g, session

from config import db
from models import User

def current_user():
    """Return the logged-in User from the session cookie, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def login_required(fn):
    """Reject requests without a valid session; otherwise expose the user as g.user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            session.pop("user_id", None)  # clear a stale cookie
            return {"errors": ["Unauthorized. Please log in."]}, 401
        g.user = user
        return fn(*args, **kwargs)

    return wrapper