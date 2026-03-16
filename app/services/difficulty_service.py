from typing import List
from app.models.enums import DifficultyLevel, AdaptiveAction

class DifficultyService:
    """
    Role: Pure calculation engine for adaptive logic.
    """
    
    DIFFICULTY_PROGRESSION = {
        DifficultyLevel.EASY: {
            AdaptiveAction.INCREASE: DifficultyLevel.MEDIUM,
            AdaptiveAction.DECREASE: DifficultyLevel.EASY,
        },
        DifficultyLevel.MEDIUM: {
            AdaptiveAction.INCREASE: DifficultyLevel.HARD,
            AdaptiveAction.DECREASE: DifficultyLevel.EASY,
        },
        DifficultyLevel.HARD: {
            AdaptiveAction.INCREASE: DifficultyLevel.HARD,
            AdaptiveAction.DECREASE: DifficultyLevel.MEDIUM,
        }
    }

    def calculate_batch_action(self, correct_list: List[bool]) -> AdaptiveAction:
        """
        Determines the shift based on a batch of 6 answers.
        Scoring Rules:
        - > 4 Correct (5 or 6): INCREASE
        - < 3 Correct (0, 1, or 2): DECREASE
        - 3 or 4 Correct: STAY
        """
        if not correct_list:
            return AdaptiveAction.STAY
            
        correct_count = sum(1 for x in correct_list if x is True)
        
        if correct_count > 4:
            return AdaptiveAction.INCREASE
        elif correct_count < 3:
            return AdaptiveAction.DECREASE
        else:
            return AdaptiveAction.STAY

    def get_next_difficulty(self, current: DifficultyLevel, action: AdaptiveAction) -> DifficultyLevel:
        if action == AdaptiveAction.STAY:
            return current
        return self.DIFFICULTY_PROGRESSION[current].get(action, current)
