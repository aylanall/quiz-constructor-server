QUIZ_DATA = {
    "title": "Тестовая викторина",
    "description": "Проверка API",
    "questions": [
        {
            "text": "Какая столица Франции?",
            "options": ["Берлин", "Париж", "Рим"],
            "correct_option_index": 1,
        },
        {
            "text": "Сколько будет 2 + 2?",
            "options": ["3", "4", "5"],
            "correct_option_index": 1,
        },
    ],
}


def create_quiz(client):
    response = client.post("/quizzes", json=QUIZ_DATA)
    assert response.status_code == 201
    return response.json()["id"]


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_quiz(client):
    response = client.post("/quizzes", json=QUIZ_DATA)

    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Тестовая викторина"
    assert len(data["questions"]) == 2

    # Правильные ответы не должны показываться при обычном просмотре.
    assert "correct_option_index" not in data["questions"][0]


def test_get_quizzes(client):
    quiz_id = create_quiz(client)

    response = client.get("/quizzes")

    assert response.status_code == 200

    quizzes = response.json()
    quiz = next(item for item in quizzes if item["id"] == quiz_id)

    assert quiz["title"] == "Тестовая викторина"
    assert quiz["question_count"] == 2


def test_get_quiz(client):
    quiz_id = create_quiz(client)

    response = client.get(f"/quizzes/{quiz_id}")

    assert response.status_code == 200
    assert response.json()["id"] == quiz_id


def test_editor_shows_correct_answers(client):
    quiz_id = create_quiz(client)

    response = client.get(f"/quizzes/{quiz_id}/editor")

    assert response.status_code == 200
    assert response.json()["questions"][0]["correct_option_index"] == 1


def test_submit_all_correct_answers(client):
    quiz_id = create_quiz(client)

    response = client.post(
        f"/quizzes/{quiz_id}/submit",
        json={"answers": [1, 1]},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["correct_count"] == 2
    assert data["total_questions"] == 2
    assert data["score_percent"] == 100
    assert all(item["is_correct"] for item in data["results"])


def test_submit_partly_correct_answers(client):
    quiz_id = create_quiz(client)

    response = client.post(
        f"/quizzes/{quiz_id}/submit",
        json={"answers": [1, 0]},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["correct_count"] == 1
    assert data["score_percent"] == 50
    assert data["results"][0]["is_correct"] is True
    assert data["results"][1]["is_correct"] is False


def test_update_quiz(client):
    quiz_id = create_quiz(client)

    updated_data = {
        "title": "Обновлённая викторина",
        "description": "Новое описание",
        "questions": [
            {
                "text": "Сколько будет 5 + 5?",
                "options": ["8", "10", "12"],
                "correct_option_index": 1,
            }
        ],
    }

    response = client.put(
        f"/quizzes/{quiz_id}",
        json=updated_data,
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Обновлённая викторина"
    assert response.json()["questions"][0]["text"] == "Сколько будет 5 + 5?"


def test_delete_quiz(client):
    quiz_id = create_quiz(client)

    response = client.delete(f"/quizzes/{quiz_id}")

    assert response.status_code == 204

    response = client.get(f"/quizzes/{quiz_id}")
    assert response.status_code == 404


def test_nonexistent_quiz(client):
    response = client.get("/quizzes/9999")

    assert response.status_code == 404


def test_submit_requires_all_answers(client):
    quiz_id = create_quiz(client)

    response = client.post(
        f"/quizzes/{quiz_id}/submit",
        json={"answers": [1]},
    )

    assert response.status_code == 422


def test_invalid_correct_answer_index(client):
    invalid_data = {
        "title": "Некорректная викторина",
        "description": "",
        "questions": [
            {
                "text": "Вопрос?",
                "options": ["Да", "Нет"],
                "correct_option_index": 5,
            }
        ],
    }

    response = client.post("/quizzes", json=invalid_data)

    assert response.status_code == 422
