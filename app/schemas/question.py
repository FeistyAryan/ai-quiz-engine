from pydantic import BaseModel, Field, validator
from typing import List, Optional
from app.models.enums import QuestionType, DifficultyLevel

class QuestionBase(BaseModel):
    question_text: str
    question_type: QuestionType
    difficulty: DifficultyLevel
    options: Optional[List[str]] = Field(None, description="List of options (min 2, max 4)")
    correct_answer: str
    explanation: Optional[str] = None

    @validator('options')
    def validate_options(cls, v, values):
        if values.get('question_type') == QuestionType.MCQ:
            if not v or len(v) < 2 or len(v) > 4:
                raise ValueError('MCQ must have between 2 and 4 options')
        elif values.get('question_type') == QuestionType.TRUE_FALSE:
            if not v or len(v) != 2:
                raise ValueError('True/False must have exactly 2 options')
        return v

class QuestionCreate(QuestionBase):
    chunk_id: int

class QuestionResponse(QuestionBase):
    id: int

    class Config:
        from_attributes = True
