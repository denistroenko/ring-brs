__version__ = '2.0.0'


import logging
import logging.handlers
from pathlib import Path
import os


def configure_logger(
        logger: object,
        info_file: str = '',
        debug_file: str = '',
        error_file: str = '',
        screen_logging: bool = False,
        date_format: str = '%Y-%m-%d %H:%M:%S',
        message_format: str = '%(asctime)s [%(name)s] %(levelname)s %(message)s',
        start_msg: str = '',
        max_bytes: int = 10485760,
        backup_counts: int = 5,
        ) -> None:
    """
    Стандартная конфигурация логгера.

    logger - Объект логгера
    screen_logging (False) - включить хендлер экрана
    info_file, debug_file, error_file- имена файлов для
    файловых хендлеров (если пустая строка - файловые хендлеры не создаются).
    start_msg - строка, записываемая в лог при старте
    """
    if not isinstance(logger, logging.Logger):
        raise TypeError('logger must be a logging.Logger')

    make_logger_dirs([info_file, debug_file, error_file])

    # set level
    logger.setLevel(logging.DEBUG)

    # create and configure formatters
    # standard formats
    file_formatter = logging.Formatter(fmt=message_format,
                                       datefmt=date_format,
                                       )
    if screen_logging:
        screen_formatter = logging.Formatter(fmt='%(message)s')
        screen_handler = logging.StreamHandler()
        screen_handler.setLevel(logging.INFO)
        screen_handler.setFormatter(screen_formatter)
        logger.addHandler(screen_handler)

    if info_file:
        file_info_handler = logging.handlers.RotatingFileHandler(
            filename=info_file, maxBytes=max_bytes, backupCount=max_bytes)
        file_info_handler.setLevel(logging.INFO)
        file_info_handler.setFormatter(file_formatter)
        logger.addHandler(file_info_handler)

    if debug_file:
        file_debug_handler = logging.handlers.RotatingFileHandler(
                filename=debug_file, maxBytes=max_bytes, backupCount=max_bytes)
        file_debug_handler.setLevel(logging.DEBUG)
        file_debug_handler.setFormatter(file_formatter)
        logger.addHandler(file_debug_handler)

    if error_file:
        file_error_handler = logging.handlers.RotatingFileHandler(
                filename=error_file, maxBytes=max_bytes, backupCount=max_bytes)
        file_error_handler.setLevel(logging.ERROR)
        file_error_handler.setFormatter(file_formatter)
        logger.addHandler(file_error_handler)

    if start_msg:
        logger.debug(start_msg)


def get_logger(
        name,
        info_file: str = '',
        debug_file: str = '',
        error_file: str = '',
        screen_logging: bool = False,
        date_format: str = '%Y-%m-%d %H:%M:%S',
        message_format: str = '%(asctime)s [%(name)s] %(levelname)s %(message)s',
        start_msg: str = '',
        max_bytes: int = 10485760,
        backup_counts: int = 5,
        ) -> object:
    """
    Возвращает объект логгера, прошедший стандартную конфигурацию.

    name - имя логгера
    screen_logging (False) - включить хендлер экрана
    info_file, debug_file, error_file- имена файлов для
    файловых хендлеров (если пустая строка - файловые хендлеры не создаются).
    start_msg - строка, записываемая в лог при старте
    """

    logger = logging.getLogger(name)

    configure_logger(logger=logger, info_file=info_file, debug_file=debug_file,
                     error_file=error_file, screen_logging=screen_logging,
                     date_format=date_format, message_format=message_format,
                     start_msg=start_msg, max_bytes=max_bytes,
                     backup_counts=backup_counts)

    return logger


def make_logger_dirs(logger_files: list):
    for logger_file in logger_files:
        if logger_file:
            Path(os.path.split(logger_file)[0]).mkdir(parents=True, exist_ok=True)
