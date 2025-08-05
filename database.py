# database.py
import sqlite3
import csv
import logging

DATABASE_NAME = 'quiz_bot.db'

def init_db():
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            question TEXT NOT NULL,
            options TEXT NOT NULL,
            answer TEXT NOT NULL,
            image_path TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS scores (
            user_id INTEGER NOT NULL,
            username TEXT,
            category TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS user_state (
            user_id INTEGER PRIMARY KEY,
            category TEXT,
            current_question_index INTEGER DEFAULT 0,
            score INTEGER DEFAULT 0,
            question_ids TEXT
        )
    ''')
    conn.commit()
    conn.close()
    logging.info("Database inizializzato con successo.")

def import_questions_from_csv(csv_path='quiz_data.csv'):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM questions")
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            question, options_str, answer, category, image = row
            c.execute(
                "INSERT INTO questions (question, options, answer, category, image_path) VALUES (?, ?, ?, ?, ?)",
                (question, options_str, answer, category, image if image else None)
            )
    conn.commit()
    conn.close()
    logging.info(f"Domande importate da {csv_path}")

def get_user_state(user_id):
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM user_state WHERE user_id = ?", (user_id,))
    state = c.fetchone()
    conn.close()
    return dict(state) if state else None

def create_user_state(user_id, category, question_ids):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute(
        "REPLACE INTO user_state (user_id, category, question_ids, current_question_index, score) VALUES (?, ?, ?, 0, 0)",
        (user_id, category, ','.join(map(str, question_ids)))
    )
    conn.commit()
    conn.close()

def update_user_state(user_id, new_index, new_score):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute(
        "UPDATE user_state SET current_question_index = ?, score = ? WHERE user_id = ?",
        (new_index, new_score, user_id)
    )
    conn.commit()
    conn.close()

def delete_user_state(user_id):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM user_state WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_categories():
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute("SELECT DISTINCT category FROM questions")
    categories = [row[0] for row in c.fetchall()]
    conn.close()
    return categories

def get_questions_by_category(category, limit=10):
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM questions WHERE category = ? ORDER BY RANDOM() LIMIT ?", (category, limit))
    questions = [dict(q) for q in c.fetchall()]
    conn.close()
    return questions

def get_question_by_id(question_id):
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM questions WHERE id = ?", (question_id,))
    question = c.fetchone()
    conn.close()
    return dict(question) if question else None

def save_final_score(user_id, username, category, score, total):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute(
        "INSERT INTO scores (user_id, username, category, score, total) VALUES (?, ?, ?, ?, ?)",
        (user_id, username, category, score, total)
    )
    conn.commit()
    conn.close()

def get_leaderboard(category):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    query = """
        SELECT username, MAX(score), total
        FROM scores
        WHERE category = ?
        GROUP BY username
        ORDER BY MAX(score) DESC, total ASC
        LIMIT 10
    """
    c.execute(query, (category,))
    leaderboard = c.fetchall()
    conn.close()
    return leaderboard

def get_user_stats(user_id):
    conn = sqlite3.connect(DATABASE_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*), AVG(score * 1.0 / total), SUM(score), SUM(total) FROM scores WHERE user_id = ?", (user_id,))
    stats = c.fetchone()
    conn.close()
    return {
        "quizzes_played": stats[0] or 0,
        "average_accuracy": (stats[1] or 0) * 100,
        "total_correct": stats[2] or 0,
        "total_questions": stats[3] or 0,
    }