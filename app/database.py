import sqlite3
from pathlib import Path


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Создаёт подключение к SQLite."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path: str | Path) -> None:
    """Создаёт таблицы базы данных, если их ещё нет."""
    connection = connect(db_path)

    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS quizzes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quiz_id INTEGER NOT NULL,
                question_text TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_option_index INTEGER NOT NULL,
                position INTEGER NOT NULL,
                FOREIGN KEY (quiz_id)
                    REFERENCES quizzes(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_questions_quiz_id
            ON questions(quiz_id);
            """
        )
        connection.commit()
    finally:
        connection.close()
