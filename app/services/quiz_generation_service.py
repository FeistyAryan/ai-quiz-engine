import json
import asyncio
from openai import AsyncOpenAI
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories import QuestionRepository, ChunkRepository
from app.models.enums import QuestionType, DifficultyLevel
from app.core.exceptions import ResourceNotFoundException, LLMServiceException
from app.core.config import settings

class QuizGenerationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.question_repo = QuestionRepository(db)
        self.chunk_repo = ChunkRepository(db)
        if not settings.DEEPSEEK_API_KEY:
            raise LLMServiceException("DEEPSEEK_API_KEY is not set in environment")
        self.client = AsyncOpenAI(
            api_key=settings.DEEPSEEK_API_KEY.strip(),
            base_url=settings.DEEPSEEK_BASE_URL
        )

    async def generate_questions_for_source(self, source_id: int) -> int:
        chunks = await self.chunk_repo.get_by_source_id(source_id)
        if not chunks:
            raise ResourceNotFoundException(f"No content chunks found for source {source_id}")

        
        chunk_ids = [c.id for c in chunks]
        
        total_generated = 0
        for cid in chunk_ids:
            try:
                questions = await self.generate_questions_for_chunk(cid)
                total_generated += len(questions)
                
                await self.db.commit()
                
                await asyncio.sleep(1)
                
            except Exception as e:
                await self.db.rollback()
                print(f"DEBUG: Skipping a chunk due to error: {e}")
                continue
            
        return total_generated

    async def generate_questions_for_chunk(self, chunk_id: int) -> List[Any]:
        chunk = await self.chunk_repo.get(chunk_id)
        if not chunk:
            raise ResourceNotFoundException(f"Chunk with id {chunk_id} not found")

        print(f"DEBUG: Generating new questions for chunk {chunk_id} (Cache Disabled)")
        prompt = f"""
            TASK: Generate 3 DIFFERENT quiz questions.
            CONTENT: {chunk.text}

            REQUIREMENTS:
            - Question 1 MUST be MCQ (Multiple Choice). The "options" field MUST contain the ACTUAL TEXT choices based on the content. Do NOT use placeholders.
            - Question 2 MUST be TRUE_FALSE.
            - Question 3 MUST be FILL_IN_THE_BLANK. Use underscores (____) where the answer should go.
            - Vary difficulty between EASY, MEDIUM, and HARD.

            STRICT JSON FORMAT:
            {{
                "questions": [
                    {{
                        "question_text": "What color is the clear daytime sky?",
                        "question_type": "MCQ",
                        "difficulty": "EASY",
                        "options": ["Red", "Blue", "Green", "Yellow"],
                        "correct_answer": "Blue",
                        "explanation": "The sky appears blue due to Rayleigh scattering."
                    }},
                    {{
                        "question_text": "The sun is a star.",
                        "question_type": "TRUE_FALSE",
                        "difficulty": "EASY",
                        "options": ["True", "False"],
                        "correct_answer": "True",
                        "explanation": "The sun is a G-type main-sequence star."
                    }},
                    {{
                        "question_text": "The capital of France is ____.",
                        "question_type": "FILL_IN_THE_BLANK",
                        "difficulty": "EASY",
                        "options": null,
                        "correct_answer": "Paris",
                        "explanation": "Paris is the capital and most populous city of France."
                    }}
                ]
            }}
            """

        try:
            # Use 120s timeout for local LLM
            response = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=settings.DEEPSEEK_MODEL_NAME,
                    messages=[
                        {"role": "system", "content": "You are a teacher that only speaks JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"}
                ),
                timeout=120.0
            )

            result = json.loads(response.choices[0].message.content)
            generated_list = result.get("questions", [])

        except asyncio.TimeoutError:
            raise LLMServiceException(f"Ollama took too long for chunk {chunk_id}")
        except Exception as e:
            raise LLMServiceException(f"Generation failed for chunk {chunk_id}: {str(e)}")

        created_questions = []
        for q_data in generated_list:
            sanitized = self._sanitize_data(q_data, chunk_id)
            if not sanitized: continue
            
            # Use raise_on_error=False to skip duplicates
            new_q = await self.question_repo.create(sanitized, raise_on_error=False)
            if new_q:
                created_questions.append(new_q)
            else:
                print(f"DEBUG: Duplicate question detected for chunk {chunk_id}, skipping.")
        
        return created_questions

    def _normalize_text(self, value: Any) -> str:
        return " ".join(str(value or "").strip().split())

    def _normalize_tf_answer(self, value: Any) -> Optional[str]:
        normalized = self._normalize_text(value).lower()
        if normalized in {"true", "t", "yes"}:
            return "True"
        if normalized in {"false", "f", "no"}:
            return "False"
        return None

    def _sanitize_data(self, data: Dict[str, Any], chunk_id: int) -> Optional[Dict[str, Any]]:
        try:
            raw_type = str(data.get("question_type", "")).upper()
            if "MCQ" in raw_type: q_type = QuestionType.MCQ
            elif "TRUE" in raw_type or "FALSE" in raw_type: q_type = QuestionType.TRUE_FALSE
            else: q_type = QuestionType.FILL_IN_THE_BLANK

            raw_diff = str(data.get("difficulty", "")).upper()
            if "MEDIUM" in raw_diff: diff = DifficultyLevel.MEDIUM
            elif "HARD" in raw_diff: diff = DifficultyLevel.HARD
            else: diff = DifficultyLevel.EASY

            question_text = self._normalize_text(data.get("question_text"))
            explanation = self._normalize_text(data.get("explanation"))
            correct_answer = self._normalize_text(data.get("correct_answer"))

            if len(question_text) < 8:
                return None

            options = data.get("options")
            if q_type == QuestionType.MCQ:
                options = [str(o).strip() for o in options if str(o).strip()] if options else []
                if len(options) < 2:
                    return None
                if not correct_answer:
                    return None
                if correct_answer.lower() not in {opt.lower() for opt in options}:
                    return None
            elif q_type == QuestionType.TRUE_FALSE:
                normalized_answer = self._normalize_tf_answer(correct_answer)
                if not normalized_answer:
                    return None
                if "____" in question_text:
                    return None
                correct_answer = normalized_answer
            else:
                if "____" not in question_text:
                    return None
                if not correct_answer:
                    return None
                options = None

            return {
                "chunk_id": chunk_id,
                "question_text": question_text,
                "question_type": q_type,
                "difficulty": diff,
                "options": options,
                "correct_answer": correct_answer,
                "explanation": explanation
            }
        except Exception:
            return None
