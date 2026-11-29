import sys
import traceback

import sentry_sdk
from sentry_sdk.integrations import logging as sentry_logging

# Important to not log the logger.error messages from django-q
# We only want to catch the exceptions, not the logger
# sentry-sdk 3 renamed ignore_logger to ignore_logger_for_events and reused
# the old name for Sentry Logs.
ignore_logger = getattr(
    sentry_logging, 'ignore_logger_for_events', sentry_logging.ignore_logger
)
ignore_logger('django-q')
ignore_logger('django_q')


def return_task_from_stack(tb) -> dict:
    """
    Function returns task information from stack trace if available
    Used to tag
    :param tb: traceback
    :return return_task: dict
    """
    return_task = {}
    if not tb:
        tb = sys.exc_info()[2]
    while 1:
        if not tb.tb_next:
            break
        tb = tb.tb_next
    stack = []
    f = tb.tb_frame
    while f:
        stack.append(f)
        f = f.f_back
    stack.reverse()
    traceback.print_exc()
    for frame in stack:
        for key, value in frame.f_locals.items():
            if 'task' == key and isinstance(value, dict):
                if value.get('id', False) and value.get('func'):
                    return value
    return return_task



class Sentry(object):

    def __init__(self, dsn, **kwargs):
        if not sentry_sdk.is_initialized():
            sentry_sdk.init(dsn, **kwargs)

    def report(self):
        error = sys.exc_info()
        tb = error[2]
        task = return_task_from_stack(tb)
        with sentry_sdk.new_scope() as scope:
            scope.set_extra('django_q_task_id', task.get('id', ''))
            scope.set_extra('django_q_task_name', task.get('name', ''))
            scope.set_extra('django_q_task_func', task.get('func', ''))
            sentry_sdk.capture_exception(error=error)


