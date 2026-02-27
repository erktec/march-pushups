"""
Timezone utilities for consistent datetime handling.
All timestamps are stored in Eastern Time (US/Eastern).
"""
from datetime import datetime
import pytz

EASTERN = pytz.timezone('US/Eastern')


def now_eastern():
    """
    Get current datetime in Eastern timezone as a naive datetime.
    This is compatible with SQLAlchemy DateTime columns that expect naive datetimes.
    """
    return datetime.now(EASTERN).replace(tzinfo=None)
