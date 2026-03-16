from sqlalchemy import Column, Integer, Text, ForeignKey, String
from sqlalchemy.orm import relationship

from .base_model import Base

class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True, index=True)
    source_document_id = Column(Integer, ForeignKey("source_documents.id"))
    chunk_number = Column(Integer, nullable=False)
    topic = Column(String, nullable=False)
    text = Column(Text, nullable=False)

    source_document = relationship("SourceDocument", back_populates="chunks")
    questions = relationship("Question", back_populates="chunk", cascade="all, delete")