import logging
import os

IS_DEV = False
LOGLEVEL = os.environ.get('LOGLEVEL', 'WARNING').upper()
if "DEV" in os.environ:
    IS_DEV = os.environ["DEV"] == "true"
    LOGLEVEL = "DEBUG"

formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

def get_logger(name: str) -> logging.Logger:
    """
    Return logger with given name
    """
    ch = logging.StreamHandler()
    ch.setLevel(LOGLEVEL)
    logger = logging.getLogger(name)
    logger.addHandler(ch)
    logger.setLevel(LOGLEVEL)
    return logger


