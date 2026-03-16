from enum import Enum

class QuestionType(str, Enum):
    MCQ = "MCQ"
    TRUE_FALSE = "TRUE_FALSE"
    FILL_IN_THE_BLANK = "FILL_IN_THE_BLANK"

class DifficultyLevel(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"

class AdaptiveAction(str, Enum):
    INCREASE = "INCREASE"
    DECREASE = "DECREASE"
    STAY = "STAY"