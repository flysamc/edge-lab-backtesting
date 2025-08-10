"""
Timeframe utilities for data handling
"""

from typing import Union, Tuple
from datetime import datetime, timedelta
import pandas as pd

def parse_timeframe(timeframe: str) -> Tuple[str, int]:
    """
    Parse timeframe string into unit and value
    
    Args:
        timeframe: Timeframe string (e.g., 'D', '4H', '1H')
    
    Returns:
        Tuple of (unit, value)
    """
    if timeframe == 'D':
        return 'D', 1
    elif timeframe == 'W':
        return 'W', 1
    elif timeframe == 'M':
        return 'M', 1
    elif timeframe.endswith('H'):
        return 'H', int(timeframe[:-1])
    elif timeframe.endswith('min'):
        return 'min', int(timeframe[:-3])
    else:
        raise ValueError(f"Unsupported timeframe: {timeframe}")

def get_bar_duration(timeframe: str) -> timedelta:
    """
    Get timedelta for a single bar
    
    Args:
        timeframe: Timeframe string
    
    Returns:
        Timedelta for one bar
    """
    unit, value = parse_timeframe(timeframe)
    
    if unit == 'D':
        return timedelta(days=value)
    elif unit == 'W':
        return timedelta(weeks=value)
    elif unit == 'M':
        return timedelta(days=30 * value)  # Approximate
    elif unit == 'H':
        return timedelta(hours=value)
    elif unit == 'min':
        return timedelta(minutes=value)
    else:
        raise ValueError(f"Unsupported unit: {unit}")

def is_intraday(timeframe: str) -> bool:
    """
    Check if timeframe is intraday
    
    Args:
        timeframe: Timeframe string
    
    Returns:
        True if intraday
    """
    unit, _ = parse_timeframe(timeframe)
    return unit in ['H', 'min']

def get_session_start(dt: datetime, timeframe: str) -> datetime:
    """
    Get session start for a given datetime
    
    Args:
        dt: Datetime
        timeframe: Timeframe string
    
    Returns:
        Session start datetime
    """
    if not is_intraday(timeframe):
        return dt.replace(hour=0, minute=0, second=0, microsecond=0)
    
    # For intraday, assume 9:30 AM start (US market)
    return dt.replace(hour=9, minute=30, second=0, microsecond=0)

def get_session_end(dt: datetime, timeframe: str) -> datetime:
    """
    Get session end for a given datetime
    
    Args:
        dt: Datetime
        timeframe: Timeframe string
    
    Returns:
        Session end datetime
    """
    if not is_intraday(timeframe):
        return dt.replace(hour=23, minute=59, second=59, microsecond=999999)
    
    # For intraday, assume 4:00 PM end (US market)
    return dt.replace(hour=16, minute=0, second=0, microsecond=0)

def is_new_session(dt: datetime, prev_dt: datetime, timeframe: str) -> bool:
    """
    Check if datetime represents a new session
    
    Args:
        dt: Current datetime
        prev_dt: Previous datetime
        timeframe: Timeframe string
    
    Returns:
        True if new session
    """
    if not is_intraday(timeframe):
        return dt.date() != prev_dt.date()
    
    # For intraday, check if we've moved to a new day
    return dt.date() != prev_dt.date()
