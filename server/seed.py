"""Reset the database and fill it with demo users and notes."""
from faker import Faker

from config import app, db
from models import Note, User

fake = Faker()

DEMO_USERNAMES = ["demo1", "demo2"]
DEMO_PASSWORD = "password123"
NOTES_PER_USER = 15

def seed():
    # Notes go first because they reference users.
    Note.query.delete()
    User.query.delete()

    for username in DEMO_USERNAMES:
        user = User(username=username)
        user.password_hash = DEMO_PASSWORD
        db.session.add(user)
        db.session.flush()  # assigns user.id before commit

        for _ in range(NOTES_PER_USER):
            db.session.add(Note(
                title=fake.sentence(nb_words=4),
                content=fake.paragraph(),
                user_id=user.id,
            ))

    db.session.commit()

if __name__ == "__main__":
    with app.app_context():
        seed()
    print(f"Seeded {len(DEMO_USERNAMES)} users with {NOTES_PER_USER} notes each.")