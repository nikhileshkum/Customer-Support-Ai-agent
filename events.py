from logger_config import get_logger

logger = get_logger(__name__)


def on_startup():
    """Application startup event"""
    logger.info("=" * 50)
    logger.info("Roots Chatbot Application Starting...")
    logger.info("=" * 50)


def on_shutdown():
    """Application shutdown event"""
    logger.info("=" * 50)
    logger.info("Roots Chatbot Application Shutting Down...")
    logger.info("=" * 50)
