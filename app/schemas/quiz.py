from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated, List, Optional
from app.models.enums import QuestionType, DifficultyLevel

NonEmptyAnswer = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class QuestionSchema(BaseModel):
    id: int
    question_text: str
    question_type: QuestionType
    difficulty: DifficultyLevel
    options: Optional[List[str]] = None
    explanation: Optional[str] = None

    class Config:
        from_attributes = True

class QuizResponse(BaseModel):
    difficulty_level: DifficultyLevel
    questions: List[QuestionSchema]

class AnswerItem(BaseModel):
    question_id: int
    selected_answer: NonEmptyAnswer

class BatchAnswerSubmit(BaseModel):
    student_id: str
    answers: List[AnswerItem] = Field(min_length=6, max_length=6)

class AnswerDetail(BaseModel):
    question_id: int
    is_correct: bool
    correct_answer: str

class BatchAnswerResponse(BaseModel):
    correct_count: int
    total_submitted: int
    next_recommended_difficulty: DifficultyLevel
    results: List[AnswerDetail]

class TopicResponse(BaseModel):
    topics: List[str]
