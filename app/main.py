import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import sqlite3
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from app.database import connect, init_db
from app.schemas import (
    AnswerResult,
    QuizCreate,
    QuizEditor,
    QuizListItem,
    QuizPublic,
    SubmitRequest,
    SubmitResponse,
)


def get_db(request: Request):
    """Открывает соединение с базой данных для запроса."""
    connection = connect(request.app.state.db_path)
    try:
        yield connection
    finally:
        connection.close()


def save_questions(
    connection: sqlite3.Connection,
    quiz_id: int,
    questions: list,
) -> None:
    """Сохраняет вопросы викторины."""
    for position, question in enumerate(questions):
        connection.execute(
            """
            INSERT INTO questions (
                quiz_id,
                question_text,
                options_json,
                correct_option_index,
                position
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                quiz_id,
                question.text,
                json.dumps(question.options, ensure_ascii=False),
                question.correct_option_index,
                position,
            ),
        )


def read_quiz(
    connection: sqlite3.Connection,
    quiz_id: int,
    include_answers: bool = False,
):
    """Получает викторину из базы данных."""
    quiz = connection.execute(
        "SELECT * FROM quizzes WHERE id = ?",
        (quiz_id,),
    ).fetchone()

    if quiz is None:
        return None

    question_rows = connection.execute(
        """
        SELECT * FROM questions
        WHERE quiz_id = ?
        ORDER BY position
        """,
        (quiz_id,),
    ).fetchall()

    questions = []

    for row in question_rows:
        question = {
            "id": row["id"],
            "text": row["question_text"],
            "options": json.loads(row["options_json"]),
            "position": row["position"],
        }

        if include_answers:
            question["correct_option_index"] = row["correct_option_index"]

        questions.append(question)

    result = {
        "id": quiz["id"],
        "title": quiz["title"],
        "description": quiz["description"],
        "created_at": quiz["created_at"],
        "questions": questions,
    }

    return result


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Подготавливает базу данных перед запуском сервера."""
    init_db(application.state.db_path)
    yield


def create_app(db_path: str | Path | None = None) -> FastAPI:
    """Создаёт экземпляр приложения."""
    if db_path is None:
        db_path = os.getenv("QUIZ_DATABASE_PATH", "quiz.db")

    application = FastAPI(
        title="Quiz Constructor API",
        description=(
            "API для создания, редактирования и прохождения викторин."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    application.state.db_path = Path(db_path)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/health")
    def health():
        return {"status": "ok"}

    @application.post(
        "/quizzes",
        response_model=QuizPublic,
        status_code=status.HTTP_201_CREATED,
    )
    def create_quiz(
        data: QuizCreate,
        connection: sqlite3.Connection = Depends(get_db),
    ):
        cursor = connection.execute(
            """
            INSERT INTO quizzes (title, description)
            VALUES (?, ?)
            """,
            (data.title, data.description),
        )

        quiz_id = cursor.lastrowid
        save_questions(connection, quiz_id, data.questions)
        connection.commit()

        return read_quiz(connection, quiz_id)

    @application.get(
        "/quizzes",
        response_model=list[QuizListItem],
    )
    def get_quizzes(
        connection: sqlite3.Connection = Depends(get_db),
    ):
        rows = connection.execute(
            """
            SELECT
                quizzes.id,
                quizzes.title,
                quizzes.description,
                quizzes.created_at,
                COUNT(questions.id) AS question_count
            FROM quizzes
            LEFT JOIN questions
                ON questions.quiz_id = quizzes.id
            GROUP BY quizzes.id
            ORDER BY quizzes.id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]

    @application.get(
        "/quizzes/{quiz_id}",
        response_model=QuizPublic,
    )
    def get_quiz(
        quiz_id: int,
        connection: sqlite3.Connection = Depends(get_db),
    ):
        quiz = read_quiz(connection, quiz_id)

        if quiz is None:
            raise HTTPException(
                status_code=404,
                detail="Викторина не найдена",
            )

        return quiz

    @application.get(
        "/quizzes/{quiz_id}/editor",
        response_model=QuizEditor,
    )
    def get_quiz_for_editing(
        quiz_id: int,
        connection: sqlite3.Connection = Depends(get_db),
    ):
        quiz = read_quiz(connection, quiz_id, include_answers=True)

        if quiz is None:
            raise HTTPException(
                status_code=404,
                detail="Викторина не найдена",
            )

        return quiz

    @application.put(
        "/quizzes/{quiz_id}",
        response_model=QuizPublic,
    )
    def update_quiz(
        quiz_id: int,
        data: QuizCreate,
        connection: sqlite3.Connection = Depends(get_db),
    ):
        existing = connection.execute(
            "SELECT id FROM quizzes WHERE id = ?",
            (quiz_id,),
        ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Викторина не найдена",
            )

        connection.execute(
            """
            UPDATE quizzes
            SET title = ?, description = ?
            WHERE id = ?
            """,
            (data.title, data.description, quiz_id),
        )

        connection.execute(
            "DELETE FROM questions WHERE quiz_id = ?",
            (quiz_id,),
        )

        save_questions(connection, quiz_id, data.questions)
        connection.commit()

        return read_quiz(connection, quiz_id)

    @application.delete(
        "/quizzes/{quiz_id}",
        status_code=status.HTTP_204_NO_CONTENT,
    )
    def delete_quiz(
        quiz_id: int,
        connection: sqlite3.Connection = Depends(get_db),
    ):
        cursor = connection.execute(
            "DELETE FROM quizzes WHERE id = ?",
            (quiz_id,),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Викторина не найдена",
            )

        connection.commit()
        return None

    @application.post(
        "/quizzes/{quiz_id}/submit",
        response_model=SubmitResponse,
    )
    def submit_answers(
        quiz_id: int,
        data: SubmitRequest,
        connection: sqlite3.Connection = Depends(get_db),
    ):
        quiz = connection.execute(
            "SELECT id FROM quizzes WHERE id = ?",
            (quiz_id,),
        ).fetchone()

        if quiz is None:
            raise HTTPException(
                status_code=404,
                detail="Викторина не найдена",
            )

        questions = connection.execute(
            """
            SELECT * FROM questions
            WHERE quiz_id = ?
            ORDER BY position
            """,
            (quiz_id,),
        ).fetchall()

        if len(data.answers) != len(questions):
            raise HTTPException(
                status_code=422,
                detail="Необходимо ответить на все вопросы",
            )

        results = []
        correct_count = 0

        for question, selected_index in zip(questions, data.answers):
            options = json.loads(question["options_json"])

            if selected_index < 0 or selected_index >= len(options):
                raise HTTPException(
                    status_code=422,
                    detail="Указан несуществующий вариант ответа",
                )

            correct_index = question["correct_option_index"]
            is_correct = selected_index == correct_index

            if is_correct:
                correct_count += 1

            results.append(
                AnswerResult(
                    question_id=question["id"],
                    question=question["question_text"],
                    selected_option_index=selected_index,
                    correct_option_index=correct_index,
                    is_correct=is_correct,
                )
            )

        total = len(questions)

        return SubmitResponse(
            quiz_id=quiz_id,
            correct_count=correct_count,
            total_questions=total,
            score_percent=round(correct_count / total * 100, 2),
            results=results,
        )

    return application


app = create_app()
