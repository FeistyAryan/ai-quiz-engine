from sqlalchemy import Column, Integer, Text, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB

from .base_model import Base
from app.models.enums import QuestionType, DifficultyLevel

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(Integer, ForeignKey("chunks.id"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    question_type = Column(Enum(QuestionType), nullable=False)
    difficulty = Column(Enum(DifficultyLevel), nullable=False)
    options = Column(JSONB, nullable=True)
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text)

    chunk = relationship("Chunk", back_populates="questions")
    answers = relationship("StudentAnswer", back_populates="question", cascade="all, delete")

    __table_args__ = (
        UniqueConstraint("question_text", "chunk_id", name="uq_question_text_chunk"),
    )