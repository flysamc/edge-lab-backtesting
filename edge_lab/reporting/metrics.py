"""
Performance metrics calculation for backtesting results
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

def calculate_metrics(
    initial_value: float,
    final_value: float,
    returns: Dict[str, Any],
    drawdown: Dict[str, Any],
    trades: Dict[str, Any],
    benchmark_returns: Optional[List[float]] = None
) -> Dict[str, Any]:
    """
    Calculate comprehensive performance metrics
    
    Args:
        initial_value: Starting portfolio value
        final_value: Ending portfolio value
        returns: Returns analyzer results
        drawdown: Drawdown analyzer results
        trades: Trade analyzer results
        benchmark_returns: Optional benchmark returns for comparison
    
    Returns:
        Dictionary with calculated metrics
    """
    # Basic return metrics
    total_return = (final_value - initial_value) / initial_value
    total_return_pct = total_return * 100
    
    # Annualized metrics
    if 'rtot' in returns:
        annual_return = returns['rtot']
    else:
        annual_return = total_return
    
    # Risk metrics
    volatility = returns.get('std', 0) * np.sqrt(252) if 'std' in returns else 0
    
    # Sharpe ratio
    risk_free_rate = 0.02  # 2% annual risk-free rate
    sharpe_ratio = 0
    if volatility > 0:
        sharpe_ratio = (annual_return - risk_free_rate) / volatility
    
    # Sortino ratio
    sortino_ratio = 0
    if 'std' in returns and returns['std'] > 0:
        negative_returns = [r for r in returns.get('returns', []) if r < 0]
        if negative_returns:
            downside_deviation = np.std(negative_returns) * np.sqrt(252)
            if downside_deviation > 0:
                sortino_ratio = (annual_return - risk_free_rate) / downside_deviation
    
    # Drawdown metrics
    max_drawdown = drawdown.get('max', {}).get('drawdown', 0) if 'max' in drawdown else 0
    max_drawdown_pct = max_drawdown * 100
    
    # Calmar ratio
    calmar_ratio = 0
    if max_drawdown_pct > 0:
        calmar_ratio = total_return_pct / max_drawdown_pct
    
    # Trade metrics
    total_trades = trades.get('total', {}).get('total', 0) if 'total' in trades else 0
    winning_trades = trades.get('won', {}).get('total', 0) if 'won' in trades else 0
    losing_trades = trades.get('lost', {}).get('total', 0) if 'lost' in trades else 0
    
    win_rate = 0
    if total_trades > 0:
        win_rate = winning_trades / total_trades
    
    # Average trade metrics
    avg_win = trades.get('won', {}).get('pnl', {}).get('average', 0) if 'won' in trades else 0
    avg_loss = trades.get('lost', {}).get('pnl', {}).get('average', 0) if 'lost' in trades else 0
    
    profit_factor = 0
    if abs(avg_loss) > 0:
        profit_factor = (avg_win * winning_trades) / (abs(avg_loss) * losing_trades)
    
    # Expected value
    expected_value = 0
    if total_trades > 0:
        expected_value = (win_rate * avg_win) + ((1 - win_rate) * avg_loss)
    
    # Maximum consecutive wins/losses
    max_consecutive_wins = trades.get('won', {}).get('streak', {}).get('current', 0) if 'won' in trades else 0
    max_consecutive_losses = trades.get('lost', {}).get('streak', {}).get('current', 0) if 'lost' in trades else 0
    
    # Recovery factor
    recovery_factor = 0
    if max_drawdown > 0:
        recovery_factor = total_return / max_drawdown
    
    # Risk-adjusted return metrics
    treynor_ratio = 0
    if 'std' in returns and returns['std'] > 0:
        beta = 1.0  # Assuming market beta of 1 for now
        treynor_ratio = (annual_return - risk_free_rate) / beta
    
    # Information ratio (if benchmark provided)
    information_ratio = 0
    if benchmark_returns:
        excess_returns = np.array(returns.get('returns', [])) - np.array(benchmark_returns)
        if len(excess_returns) > 0:
            tracking_error = np.std(excess_returns) * np.sqrt(252)
            if tracking_error > 0:
                information_ratio = np.mean(excess_returns) * 252 / tracking_error
    
    # Compile metrics
    metrics = {
        'returns': {
            'total_return': total_return,
            'total_return_pct': total_return_pct,
            'annual_return': annual_return,
            'annual_return_pct': annual_return * 100
        },
        'risk': {
            'volatility': volatility,
            'volatility_pct': volatility * 100,
            'max_drawdown': max_drawdown,
            'max_drawdown_pct': max_drawdown_pct,
            'var_95': calculate_var(returns.get('returns', []), 0.95),
            'cvar_95': calculate_cvar(returns.get('returns', []), 0.95)
        },
        'ratios': {
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'calmar_ratio': calmar_ratio,
            'treynor_ratio': treynor_ratio,
            'information_ratio': information_ratio,
            'recovery_factor': recovery_factor
        },
        'trades': {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'win_rate_pct': win_rate * 100,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'expected_value': expected_value,
            'max_consecutive_wins': max_consecutive_wins,
            'max_consecutive_losses': max_consecutive_losses
        },
        'portfolio': {
            'initial_value': initial_value,
            'final_value': final_value,
            'net_profit': final_value - initial_value,
            'net_profit_pct': total_return_pct
        }
    }
    
    return metrics

def calculate_var(returns: List[float], confidence_level: float) -> float:
    """Calculate Value at Risk"""
    if not returns:
        return 0
    return np.percentile(returns, (1 - confidence_level) * 100)

def calculate_cvar(returns: List[float], confidence_level: float) -> float:
    """Calculate Conditional Value at Risk (Expected Shortfall)"""
    if not returns:
        return 0
    var = calculate_var(returns, confidence_level)
    tail_returns = [r for r in returns if r <= var]
    return np.mean(tail_returns) if tail_returns else var

def calculate_rolling_metrics(
    portfolio_values: List[float],
    window: int = 252
) -> Dict[str, List[float]]:
    """
    Calculate rolling performance metrics
    
    Args:
        portfolio_values: List of portfolio values over time
        window: Rolling window size in days
    
    Returns:
        Dictionary with rolling metrics
    """
    if len(portfolio_values) < window:
        return {}
    
    # Calculate returns
    returns = np.diff(portfolio_values) / portfolio_values[:-1]
    
    # Rolling metrics
    rolling_returns = []
    rolling_volatility = []
    rolling_sharpe = []
    rolling_drawdown = []
    
    for i in range(window, len(returns)):
        window_returns = returns[i-window:i]
        
        # Rolling return
        rolling_return = np.mean(window_returns) * 252
        
        # Rolling volatility
        rolling_vol = np.std(window_returns) * np.sqrt(252)
        
        # Rolling Sharpe
        rolling_sharpe_val = 0
        if rolling_vol > 0:
            rolling_sharpe_val = (rolling_return - 0.02) / rolling_vol
        
        # Rolling drawdown
        window_values = portfolio_values[i-window:i]
        peak = np.maximum.accumulate(window_values)
        drawdown = (window_values - peak) / peak
        rolling_dd = np.min(drawdown)
        
        rolling_returns.append(rolling_return)
        rolling_volatility.append(rolling_vol)
        rolling_sharpe.append(rolling_sharpe_val)
        rolling_drawdown.append(rolling_dd)
    
    return {
        'rolling_returns': rolling_returns,
        'rolling_volatility': rolling_volatility,
        'rolling_sharpe': rolling_sharpe,
        'rolling_drawdown': rolling_drawdown
    }
