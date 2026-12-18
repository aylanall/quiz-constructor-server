from pydantic import BaseModel, Field, field_validator, model_validator


class QuestionCreate(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_option_index: int = Field(ge=0)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Текст вопроса не может быть пустым")
        return value

    @field_validator("options")
    @classmethod
    def validate_options(cls, value: list[str]) -> list[str]:
        cleaned = [option.strip() for option in value]

        if any(not option for option in cleaned):
            raise ValueError("Варианты ответов не могут быть пустыми")

        return cleaned

    @model_validator(mode="after")
    def validate_correct_option(self):
        if self.correct_option_index >= len(self.options):
            raise ValueError(
                "Номер правильного ответа выходит за пределы списка вариантов"
            )
        return self


class QuizCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    questions: list[QuestionCreate] = Field(min_length=1, max_length=50)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Название викторины не может быть пустым")
        return value


class QuestionPublic(BaseModel):
    id: int
    text: str
    options: list[str]
    position: int


class QuestionEditor(QuestionPublic):
    correct_option_index: int


class QuizPublic(BaseModel):
    id: int
    title: str
    description: str
    created_at: str
    questions: list[QuestionPublic]


class QuizEditor(BaseModel):
    id: int
    title: str
    description: str
    created_at: str
    questions: list[QuestionEditor]


class QuizListItem(BaseModel):
    id: int
    title: str
    description: str
    created_at: str
    question_count: int


class SubmitRequest(BaseModel):
    answers: list[int] = Field(min_length=1, max_length=50)


class AnswerResult(BaseModel):
    question_id: int
    question: str
    selected_option_index: int
    correct_option_index: int
    is_correct: bool


class SubmitResponse(BaseModel):
    quiz_id: int
    correct_count: int
    total_questions: int
    score_percent: float
    results: list[AnswerResult]
