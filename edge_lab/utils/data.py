"""
Data utilities for downloading and caching OHLCV data
"""

import os
import pandas as pd
import yfinance as yf
from pathlib import Path
from typing import List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class DataManager:
    """Manages data downloading and caching"""
    
    def __init__(self, cache_dir: str = "data"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
    
    def download_data(
        self, 
        symbol: str, 
        start_date: str, 
        end_date: str, 
        timeframe: str = "D"
    ) -> pd.DataFrame:
        """
        Download and cache OHLCV data
        
        Args:
            symbol: Trading symbol
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            timeframe: Timeframe (D for daily, 4H for 4-hour)
        
        Returns:
            DataFrame with OHLCV data
        """
        cache_file = self.cache_dir / f"{symbol}_{timeframe}.csv"
        
        # Check if we need to download
        if cache_file.exists():
            cached_data = pd.read_csv(cache_file, index_col=0, parse_dates=True)
            cached_start = cached_data.index.min()
            cached_end = cached_data.index.max()
            
            requested_start = pd.to_datetime(start_date)
            requested_end = pd.to_datetime(end_date)
            
            # Ensure both timestamps are timezone-naive for comparison
            if cached_start.tz is not None:
                cached_start = cached_start.tz_localize(None)
            if cached_end.tz is not None:
                cached_end = cached_end.tz_localize(None)
            if requested_start.tz is not None:
                requested_start = requested_start.tz_localize(None)
            if requested_end.tz is not None:
                requested_end = requested_end.tz_localize(None)
            
            # If cached data covers requested range, return it
            if cached_start <= requested_start and cached_end >= requested_end:
                logger.info(f"Using cached data for {symbol}")
                return cached_data.loc[requested_start:requested_end]
        
        # Download new data
        logger.info(f"Downloading data for {symbol} from {start_date} to {end_date}")
        
        if timeframe == "4H":
            # Download 1H data and resample to 4H
            ticker = yf.Ticker(symbol)
            data = ticker.history(start=start_date, end=end_date, interval="1h")
            data = data.resample("4H").agg({
                'Open': 'first',
                'High': 'max',
                'Low': 'min',
                'Close': 'last',
                'Volume': 'sum'
            }).dropna()
        else:
            # Download daily data
            ticker = yf.Ticker(symbol)
            data = ticker.history(start=start_date, end=end_date, interval="1d")
        
        # Clean and standardize columns - only keep OHLCV
        data = data[['Open', 'High', 'Low', 'Close', 'Volume']]
        data.columns = ['open', 'high', 'low', 'close', 'volume']
        data.index.name = 'datetime'
        
        # Ensure timezone-naive index for consistency
        if data.index.tz is not None:
            data.index = data.index.tz_localize(None)
        
        # Cache the data
        data.to_csv(cache_file)
        logger.info(f"Cached data for {symbol} to {cache_file}")
        
        return data
    
    def get_data(
        self, 
        symbols: List[str], 
        start_date: str, 
        end_date: str, 
        timeframe: str = "D"
    ) -> dict:
        """
        Get data for multiple symbols
        
        Args:
            symbols: List of trading symbols
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            timeframe: Timeframe
        
        Returns:
            Dict mapping symbols to DataFrames
        """
        data = {}
        for symbol in symbols:
            try:
                data[symbol] = self.download_data(symbol, start_date, end_date, timeframe)
            except Exception as e:
                logger.error(f"Failed to download data for {symbol}: {e}")
                continue
        
        return data
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        Validate OHLCV data for consistency
        
        Args:
            data: OHLCV DataFrame
        
        Returns:
            True if data is valid
        """
        if data.empty:
            return False
        
        # Check for required columns
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        if not all(col in data.columns for col in required_cols):
            return False
        
        # Check for logical consistency
        logical_checks = (
            (data['high'] >= data['low']).all() and
            (data['high'] >= data['open']).all() and
            (data['high'] >= data['close']).all() and
            (data['low'] <= data['open']).all() and
            (data['low'] <= data['close']).all()
        )
        
        if not logical_checks:
            return False
        
        # Check for missing values
        if data.isnull().any().any():
            return False
        
        return True
