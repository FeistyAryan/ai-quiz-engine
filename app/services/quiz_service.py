from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories import QuestionRepository, StudentAnswerRepository
from app.services.difficulty_service import DifficultyService
from app.models.enums import DifficultyLevel, QuestionType
from app.core.exceptions import ResourceNotFoundException, BusinessLogicException

class QuizService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.question_repo = QuestionRepository(db)
        self.answer_repo = StudentAnswerRepository(db)
        self.difficulty_service = DifficultyService()

    async def get_quiz_batch(
        self, 
        source_id: int, 
        topic: Optional[str] = None,
        forced_difficulty: DifficultyLevel = DifficultyLevel.EASY
    ) -> Dict[str, Any]:
        mcq = await self.question_repo.get_random_by_type(source_id, QuestionType.MCQ, forced_difficulty, topic, 2)
        tf = await self.question_repo.get_random_by_type(source_id, QuestionType.TRUE_FALSE, forced_difficulty, topic, 2)
        fill = await self.question_repo.get_random_by_type(source_id, QuestionType.FILL_IN_THE_BLANK, forced_difficulty, topic, 2)

        questions = [q for q in (mcq + tf + fill) if self._is_usable_question(q)]
        
        if len(questions) < 6:
            fallback = await self.question_repo.get_any_random(source_id, forced_difficulty, topic, 12)
            questions = []
            seen_ids = set()
            for question in fallback:
                if question.id in seen_ids or not self._is_usable_question(question):
                    continue
                seen_ids.add(question.id)
                questions.append(question)
                if len(questions) == 6:
                    break

        if len(questions) < 6:
            raise ResourceNotFoundException(f"No questions found for source {source_id} and difficulty {forced_difficulty}")

        return {
            "difficulty_level": forced_difficulty,
            "questions": questions
        }

    def _is_usable_question(self, question: Any) -> bool:
        question_text = (question.question_text or "").strip()
        correct_answer = (question.correct_answer or "").strip()

        if len(question_text) < 8 or not correct_answer:
            return False

        if question.question_type == QuestionType.MCQ:
            options = question.options or []
            normalized_options = {str(option).strip().lower() for option in options if str(option).strip()}
            return len(normalized_options) >= 2 and correct_answer.lower() in normalized_options

        if question.question_type == QuestionType.TRUE_FALSE:
            return "____" not in question_text and correct_answer.lower() in {"true", "false"}

        if question.question_type == QuestionType.FILL_IN_THE_BLANK:
            return "____" in question_text

        return False

    async def submit_answers(self, student_id: str, answers: List[Dict[str, Any]]) -> Dict[str, Any]:
        if len(answers) != 6:
            raise BusinessLogicException("Exactly 6 answers are required for batch submission")

        submitted_ids = [ans["question_id"] for ans in answers]
        if len(set(submitted_ids)) != len(submitted_ids):
            raise BusinessLogicException("Duplicate question IDs are not allowed in batch submission")

        results = []
        correct_list = []
        current_batch_diff: Optional[DifficultyLevel] = None
        
        for ans in answers:
            q_id = ans["question_id"]
            selected = str(ans["selected_answer"])

            if not selected.strip():
                raise BusinessLogicException("All submitted answers must be non-empty")
            
            question = await self.question_repo.get(q_id)
            if not question:
                raise ResourceNotFoundException(f"Question {q_id} was not found")

            if current_batch_diff is None:
                current_batch_diff = question.difficulty
            elif question.difficulty != current_batch_diff:
                raise BusinessLogicException("All submitted questions must belong to the same difficulty batch")
                
            is_correct = selected.strip().lower() == question.correct_answer.strip().lower()
            correct_list.append(is_correct)
            
            await self.answer_repo.create({
                "student_id": student_id,
                "question_id": q_id,
                "selected_answer": selected,
                "is_correct": is_correct
            })
            
            results.append({
                "question_id": q_id,
                "is_correct": is_correct,
                "correct_answer": question.correct_answer
            })

        if current_batch_diff is None:
            raise BusinessLogicException("Unable to determine the current batch difficulty")

        action = self.difficulty_service.calculate_batch_action(correct_list)
        next_diff = self.difficulty_service.get_next_difficulty(current_batch_diff, action)
        
        await self.db.commit()
        
        return {
            "correct_count": sum(1 for x in correct_list if x),
            "total_submitted": len(results),
            "next_recommended_difficulty": next_diff,
            "results": results
        }
