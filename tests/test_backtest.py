"""
Tests for the Edge Lab backtesting framework
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from edge_lab.engines.backtest import BacktestEngine, BacktestConfig
from edge_lab.reporting.metrics import calculate_metrics
from edge_lab.risk.sizing import position_size, PositionSize

class TestBacktestConfig:
    """Test BacktestConfig class"""
    
    def test_valid_config(self):
        """Test creating a valid configuration"""
        config = BacktestConfig(
            strategy='trend_breakout',
            symbols=['AAPL'],
            start_date='2020-01-01',
            end_date='2023-12-31',
            risk_pct=0.01,
            initial_cash=100000
        )
        
        assert config.strategy == 'trend_breakout'
        assert config.symbols == ['AAPL']
        assert config.start_date == '2020-01-01'
        assert config.end_date == '2023-12-31'
        assert config.risk_pct == 0.01
        assert config.initial_cash == 100000
    
    def test_default_values(self):
        """Test default configuration values"""
        config = BacktestConfig(
            strategy='trend_breakout',
            symbols=['AAPL'],
            start_date='2020-01-01',
            end_date='2023-12-31'
        )
        
        assert config.timeframe == 'D'
        assert config.commission == 0.0005
        assert config.slippage == 0.0001
        assert config.risk_pct == 0.005
        assert config.initial_cash == 100000

class TestMetrics:
    """Test metrics calculation"""
    
    def test_calculate_metrics_basic(self):
        """Test basic metrics calculation"""
        initial_value = 100000
        final_value = 110000
        
        returns = {'rtot': 0.10, 'std': 0.15}
        drawdown = {'max': {'drawdown': 0.05}}
        trades = {
            'total': {'total': 10},
            'won': {'total': 6, 'pnl': {'average': 1000}},
            'lost': {'total': 4, 'pnl': {'average': -500}}
        }
        
        metrics = calculate_metrics(
            initial_value=initial_value,
            final_value=final_value,
            returns=returns,
            drawdown=drawdown,
            trades=trades
        )
        
        assert metrics['returns']['total_return_pct'] == 10.0
        assert metrics['risk']['max_drawdown_pct'] == 5.0
        assert metrics['trades']['win_rate_pct'] == 60.0
        assert metrics['trades']['total_trades'] == 10
    
    def test_calculate_metrics_empty_trades(self):
        """Test metrics calculation with no trades"""
        initial_value = 100000
        final_value = 100000
        
        returns = {'rtot': 0.0, 'std': 0.0}
        drawdown = {'max': {'drawdown': 0.0}}
        trades = {}
        
        metrics = calculate_metrics(
            initial_value=initial_value,
            final_value=final_value,
            returns=returns,
            drawdown=drawdown,
            trades=trades
        )
        
        assert metrics['returns']['total_return_pct'] == 0.0
        assert metrics['risk']['max_drawdown_pct'] == 0.0
        assert metrics['trades']['total_trades'] == 0

class TestPositionSizing:
    """Test position sizing calculations"""
    
    def test_position_size_basic(self):
        """Test basic position size calculation"""
        equity = 100000
        risk_pct = 0.01
        entry_price = 100
        stop_price = 95
        
        result = position_size(equity, risk_pct, entry_price, stop_price)
        
        assert isinstance(result, PositionSize)
        assert result.shares > 0
        assert result.risk_amount > 0
        assert result.entry_price == entry_price
        assert result.stop_price == stop_price
    
    def test_position_size_validation(self):
        """Test position size validation"""
        # Test invalid equity
        with pytest.raises(ValueError):
            position_size(0, 0.01, 100, 95)
        
        # Test invalid risk percentage
        with pytest.raises(ValueError):
            position_size(100000, 1.5, 100, 95)
        
        # Test invalid prices
        with pytest.raises(ValueError):
            position_size(100000, 0.01, 0, 95)
        
        # Test same entry and stop prices
        with pytest.raises(ValueError):
            position_size(100000, 0.01, 100, 100)

class TestBacktestEngine:
    """Test BacktestEngine class"""
    
    @patch('edge_lab.engines.backtest.DataManager')
    @patch('edge_lab.engines.backtest.RiskGate')
    def test_engine_initialization(self, mock_risk_gate, mock_data_manager):
        """Test engine initialization"""
        config = BacktestConfig(
            strategy='trend_breakout',
            symbols=['AAPL'],
            start_date='2020-01-01',
            end_date='2023-12-31'
        )
        
        engine = BacktestEngine(config)
        
        assert engine.config == config
        assert engine.output_dir.exists()
        assert engine.run_dir.exists()
    
    def test_get_strategy_class(self):
        """Test strategy class retrieval"""
        config = BacktestConfig(
            strategy='trend_breakout',
            symbols=['AAPL'],
            start_date='2020-01-01',
            end_date='2023-12-31'
        )
        
        engine = BacktestEngine(config)
        
        # This should work if the strategy exists
        try:
            strategy_class = engine._get_strategy_class()
            assert strategy_class is not None
        except ImportError:
            # Strategy module might not be available in test environment
            pass
    
    def test_invalid_strategy(self):
        """Test handling of invalid strategy names"""
        config = BacktestConfig(
            strategy='invalid_strategy',
            symbols=['AAPL'],
            start_date='2020-01-01',
            end_date='2023-12-31'
        )
        
        engine = BacktestEngine(config)
        
        with pytest.raises(ValueError):
            engine._get_strategy_class()

if __name__ == '__main__':
    pytest.main([__file__])
