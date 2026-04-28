from fastapi import HTTPException
from logger_config import get_logger

logger = get_logger(__name__)


class ChatbotException(Exception):
    """Base exception for chatbot errors"""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        logger.error(f"{self.__class__.__name__}: {message}")
        super().__init__(self.message)


class ValidationError(ChatbotException):
    """Raised when input validation fails"""

    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class DataNotFoundError(ChatbotException):
    """Raised when requested data is not found"""

    def __init__(self, message: str):
        super().__init__(message, status_code=404)


class RateLimitError(ChatbotException):
    """Raised when rate limit is exceeded"""

    def __init__(self, message: str):
        super().__init__(message, status_code=429)


def handle_exception(exc: Exception) -> HTTPException:
    """Convert chatbot exceptions to HTTP exceptions"""
    if isinstance(exc, ChatbotException):
        return HTTPException(status_code=exc.status_code, detail=exc.message)
    
    logger.error(f"Unexpected error: {str(exc)}")
    return HTTPException(status_code=500, detail="Internal server error")
