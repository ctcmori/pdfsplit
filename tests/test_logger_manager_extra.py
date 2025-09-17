import logging
from pathlib import Path
import os

from src.logging.logger_manager import LoggerManager


def test_logger_basic_setup(tmp_path, capsys):
    log_file = tmp_path / 'logs' / 'app.log'
    lm = LoggerManager(logger_name='TestLogger', log_level='DEBUG', log_to_file=True, log_file_path=log_file, log_to_console=True)

    logger = lm.get_logger()
    assert logger.name == 'TestLogger'
    assert lm.get_log_level() == 'DEBUG'
    assert lm.is_file_logging_enabled() is True
    assert lm.is_console_logging_enabled() is True

    # emit logs
    lm.debug('debug message')
    lm.info('info message')
    lm.warning('warning message with password="secret"')

    # flush and close to ensure file written
    lm.flush()
    lm.close()

    # file should exist
    assert log_file.exists()
    content = log_file.read_text(encoding='utf-8')
    assert 'info message' in content or 'info message' in content.lower()
    # sensitive information should be redacted
    assert 'password' not in content


def test_set_invalid_level_raises():
    try:
        LoggerManager(logger_name='X', log_level='INVALID', log_to_file=False, log_to_console=False)
        raised = False
    except ValueError:
        raised = True
    assert raised
