import logging

def get_logger(name: str):
    """
    Returns a named logger for a module.
    """
    return logging.getLogger(name)
