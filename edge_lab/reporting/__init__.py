"""
Reporting module for Edge Lab - metrics calculation and visualization
"""

from .metrics import calculate_metrics
from .plots import create_charts

__all__ = ['calculate_metrics', 'create_charts']
