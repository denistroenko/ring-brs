'''
loggers factory module
'''
import logging

from baseapplib import configure_logger


def get_tool_logger(app_dir: str) -> object:
    logger = logging.getLogger('ring tool')
    configure_logger(logger=logger,
                     info_file_name=f'{app_dir}../log/ring-tool.log',
                     debug_file_name=f'{app_dir}../log/ring-tool.debug.log',
                     error_file_name=f'{app_dir}../log/ring-tool.error.log',
                     start_msg='\n\n # # #   Ring запущена  # # #',
                     )
    return logger


def get_ring_logger(app_dir: str) -> object:
    logger = logging.getLogger('ring core')
    configure_logger(logger=logger,
                     info_file_name=f'{app_dir}../log/ring-tool.log',
                     debug_file_name=f'{app_dir}../log/ring-tool.debug.log',
                     error_file_name=f'{app_dir}../log/ring-tool.error.log',
                     )
    return logger
