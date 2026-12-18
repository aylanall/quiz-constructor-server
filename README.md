# Quiz Constructor



Серверное приложение для создания, редактирования и прохождения викторин.



## Возможности



\- Создание викторин.

\- Просмотр списка викторин.

\- Просмотр отдельных викторин.

\- Редактирование и удаление викторин.

\- Добавление вопросов и вариантов ответов.

\- Проверка ответов пользователей.

\- Подсчёт количества правильных ответов и итогового балла.

\- Хранение данных в SQLite.



## Технологии



\- Python 3.11

\- FastAPI

\- SQLite

\- Pytest

\- Docker

\- GitHub Actions

\- OpenAPI

\- Swagger UI



## Документация API



После публикации документация будет доступна:



https://aylanll.github.io/quiz-constructor-server/



Локальная документация:



http://127.0.0.1:8000/docs



## Локальный запуск



Создание виртуального окружения:



```powershell

python -m venv .venv

```



Установка зависимостей:



```powershell

.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt

```



Запуск сервера:



```powershell

.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload

```



## Автоматические тесты



```powershell

.\\.venv\\Scripts\\python.exe -m pytest -v

```



## Docker



Имя Docker-образа:



`ghcr.io/aylanall/quiz-constructor-server:latest`



Скачивание образа:



```bash

docker pull ghcr.io/aylanall/quiz-constructor-server:latest

```



Запуск контейнера:



```bash

docker run -d --name quiz-constructor -p 8000:8000 -v quiz\_constructor\_data:/data ghcr.io/aylanall/quiz-constructor-server:latest

```



Документация после запуска:



http://127.0.0.1:8000/docs



## CI/CD



GitHub Actions автоматически запускает тесты при создании Pull Request в ветку main.



При отправке изменений в main после успешных тестов:



\- документация публикуется в GitHub Pages;

\- Docker-образ публикуется в GitHub Container Registry (GHCR).


