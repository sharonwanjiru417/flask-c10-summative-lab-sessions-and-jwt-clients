from config import app, db
from models import Note, User

if __name__ == "__main__":
    app.run(port=5555, debug=True)