import sqlite3
from datetime import date

DB_NAME = "word_fox.db"

STARTER_WORDS = [
    ("Hola", "Hello"),
    ("Adiós", "Goodbye"),
    ("Gracias", "Thank you"),
    ("Por favor", "Please"),
    ("Sí", "Yes"),
    ("No", "No"),
    ("Amigo", "Friend"),
    ("Agua", "Water"),
    ("Comida", "Food"),
    ("Casa", "House"),
    ("Libro", "Book"),
    ("Gato", "Cat"),
    ("Perro", "Dog"),
    ("Sol", "Sun"),
    ("Tiempo", "Time / Weather")
]

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            spanish TEXT NOT NULL,
            translation TEXT NOT NULL,
            mistakes INTEGER DEFAULT 0
        )
    """)
    try:
        cursor.execute("ALTER TABLE words ADD COLUMN mistakes INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            streak INTEGER DEFAULT 0,
            last_practice_date TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_word(user_id: int, spanish: str, translation: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO words (user_id, spanish, translation, mistakes) VALUES (?, ?, ?, 0)",
        (user_id, spanish.strip(), translation.strip())
    )
    conn.commit()
    conn.close()

def get_words(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, spanish, translation, mistakes FROM words WHERE user_id = ?",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_word(word_id: int, user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM words WHERE id = ? AND user_id = ?",
        (word_id, user_id)
    )
    conn.commit()
    conn.close()

def add_starter_words(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT spanish, translation FROM words WHERE user_id = ?", (user_id,))
    existing = set((row[0].lower(), row[1].lower()) for row in cursor.fetchall())
    
    added_count = 0
    for spanish, translation in STARTER_WORDS:
        if (spanish.lower(), translation.lower()) not in existing:
            cursor.execute(
                "INSERT INTO words (user_id, spanish, translation, mistakes) VALUES (?, ?, ?, 0)",
                (user_id, spanish, translation)
            )
            added_count += 1
            
    conn.commit()
    conn.close()
    return added_count

def increment_mistake(word_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE words SET mistakes = mistakes + 1 WHERE id = ?",
        (word_id,)
    )
    conn.commit()
    conn.close()

def get_practice_words(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, spanish, translation, mistakes FROM words WHERE user_id = ? ORDER BY mistakes DESC, RANDOM() LIMIT 5",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def record_practice_session(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    today = date.today().isoformat()
    
    cursor.execute("SELECT streak, last_practice_date FROM profiles WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if not row:
        cursor.execute(
            "INSERT INTO profiles (user_id, streak, last_practice_date) VALUES (?, 1, ?)",
            (user_id, today)
        )
    else:
        streak, last_date = row
        if last_date == today:
            pass
        elif last_date:
            last_date_obj = date.fromisoformat(last_date)
            today_obj = date.today()
            delta_days = (today_obj - last_date_obj).days
            if delta_days == 1:
                streak += 1
            elif delta_days > 1:
                streak = 1
            cursor.execute(
                "UPDATE profiles SET streak = ?, last_practice_date = ? WHERE user_id = ?",
                (streak, today, user_id)
            )
        else:
            cursor.execute(
                "UPDATE profiles SET streak = 1, last_practice_date = ? WHERE user_id = ?",
                (today, user_id)
            )
    conn.commit()
    conn.close()

def get_profile(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT streak FROM profiles WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    streak = row[0] if row else 0
    
    cursor.execute(
        "SELECT spanish, translation, mistakes FROM words WHERE user_id = ? AND mistakes > 0 ORDER BY mistakes DESC LIMIT 3",
        (user_id,)
    )
    hardest_words = cursor.fetchall()
    conn.close()
    return streak, hardest_words
