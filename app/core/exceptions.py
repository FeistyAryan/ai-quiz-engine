class QuizEngineException(Exception):
    """Base exception for the AI Quiz Engine."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class ResourceNotFoundException(QuizEngineException):
    def __init__(self, message: str = "The requested resource was not found"):
        super().__init__(message, status_code=404)

class LLMServiceException(QuizEngineException):
    def __init__(self, message: str = "External LLM service error"):
        super().__init__(message, status_code=502)

class IngestionException(QuizEngineException):
    def __init__(self, message: str = "Content ingestion failed"):
        super().__init__(message, status_code=422)

class BusinessLogicException(QuizEngineException):
    def __init__(self, message: str = "Business logic violation"):
        super().__init__(message, status_code=400)
