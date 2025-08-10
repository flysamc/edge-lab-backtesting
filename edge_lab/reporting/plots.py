"""
Charting and visualization for backtesting results
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from pathlib import Path
import seaborn as sns

# Set style
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")

def create_charts(
    strategy,
    output_dir: str = "charts",
    save_format: str = "png",
    dpi: int = 300
) -> None:
    """
    Create comprehensive charts for backtesting results
    
    Args:
        strategy: Backtrader strategy object with results
        output_dir: Directory to save charts
        save_format: Chart file format (png, pdf, svg)
        dpi: Chart resolution
    """
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Create portfolio value chart
    create_portfolio_chart(strategy, output_path, save_format, dpi)
    
    # Create drawdown chart
    create_drawdown_chart(strategy, output_path, save_format, dpi)
    
    # Create trade analysis charts
    create_trade_charts(strategy, output_path, save_format, dpi)
    
    # Create equity curve chart
    create_equity_chart(strategy, output_path, save_format, dpi)
    
    # Create monthly returns heatmap
    create_monthly_returns_heatmap(strategy, output_path, save_format, dpi)
    
    print(f"Charts saved to: {output_path}")

def create_portfolio_chart(
    strategy,
    output_path: Path,
    save_format: str,
    dpi: int
) -> None:
    """Create portfolio value over time chart"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Get portfolio values
    portfolio_values = strategy.broker.get_value()
    
    # Create date range
    if hasattr(strategy, 'datas') and strategy.datas:
        data = strategy.datas[0]
        dates = [data.datetime.date(i) for i in range(len(data))]
        
        # Plot portfolio value
        ax.plot(dates, portfolio_values, linewidth=2, color='blue', alpha=0.8)
        ax.fill_between(dates, portfolio_values, alpha=0.3, color='blue')
        
        # Formatting
        ax.set_title('Portfolio Value Over Time', fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Portfolio Value ($)', fontsize=12)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
        
        # Add value annotations
        ax.annotate(f'Start: ${portfolio_values[0]:,.0f}', 
                   xy=(dates[0], portfolio_values[0]), 
                   xytext=(10, 10), textcoords='offset points',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
        
        ax.annotate(f'End: ${portfolio_values[-1]:,.0f}', 
                   xy=(dates[-1], portfolio_values[-1]), 
                   xytext=(10, 10), textcoords='offset points',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(output_path / f'portfolio_value.{save_format}', dpi=dpi, bbox_inches='tight')
    plt.close()

def create_drawdown_chart(
    strategy,
    output_path: Path,
    save_format: str,
    dpi: int
) -> None:
    """Create drawdown chart"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Get drawdown data
    drawdown = strategy.analyzers.drawdown.get_analysis()
    
    if 'drawdown' in drawdown:
        dd_data = drawdown['drawdown']
        dates = list(dd_data.keys())
        dd_values = list(dd_data.values())
        
        # Convert to percentages
        dd_pct = [dd * 100 for dd in dd_values]
        
        # Plot drawdown
        ax.fill_between(dates, dd_pct, 0, alpha=0.3, color='red')
        ax.plot(dates, dd_pct, linewidth=2, color='red', alpha=0.8)
        
        # Add zero line
        ax.axhline(y=0, color='black', linestyle='-', alpha=0.5)
        
        # Formatting
        ax.set_title('Portfolio Drawdown', fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Drawdown (%)', fontsize=12)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
        
        # Add max drawdown annotation
        max_dd = min(dd_pct)
        max_dd_idx = dd_pct.index(max_dd)
        ax.annotate(f'Max DD: {max_dd:.2f}%', 
                   xy=(dates[max_dd_idx], max_dd), 
                   xytext=(10, -20), textcoords='offset points',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
    
    plt.tight_layout()
    plt.savefig(output_path / f'drawdown.{save_format}', dpi=dpi, bbox_inches='tight')
    plt.close()

def create_trade_charts(
    strategy,
    output_path: Path,
    save_format: str,
    dpi: int
) -> None:
    """Create trade analysis charts"""
    trades = strategy.analyzers.trades.get_analysis()
    
    if not trades:
        return
    
    # Create subplots
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. Trade P&L distribution
    if 'pnl' in trades:
        pnl_data = trades['pnl']
        if 'net' in pnl_data and 'pnl' in pnl_data['net']:
            pnl_values = pnl_data['net']['pnl']
            ax1.hist(pnl_values, bins=30, alpha=0.7, color='green', edgecolor='black')
            ax1.set_title('Trade P&L Distribution', fontsize=14, fontweight='bold')
            ax1.set_xlabel('P&L ($)', fontsize=12)
            ax1.set_ylabel('Frequency', fontsize=12)
            ax1.axvline(x=0, color='red', linestyle='--', alpha=0.8)
            ax1.grid(True, alpha=0.3)
    
    # 2. Win/Loss ratio
    if 'total' in trades and 'total' in trades['total']:
        total_trades = trades['total']['total']
        if 'won' in trades and 'total' in trades['won']:
            won_trades = trades['won']['total']
            lost_trades = total_trades - won_trades
            
            labels = ['Winning Trades', 'Losing Trades']
            sizes = [won_trades, lost_trades]
            colors = ['lightgreen', 'lightcoral']
            
            ax2.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
            ax2.set_title('Win/Loss Ratio', fontsize=14, fontweight='bold')
    
    # 3. Trade duration
    if 'len' in trades:
        len_data = trades['len']
        if 'total' in len_data and 'average' in len_data['total']:
            avg_duration = len_data['total']['average']
            ax3.bar(['Average'], [avg_duration], color='skyblue', alpha=0.7)
            ax3.set_title('Average Trade Duration', fontsize=14, fontweight='bold')
            ax3.set_ylabel('Days', fontsize=12)
            ax3.grid(True, alpha=0.3)
    
    # 4. Consecutive wins/losses
    if 'won' in trades and 'streak' in trades['won']:
        won_streak = trades['won']['streak'].get('current', 0)
        lost_streak = trades.get('lost', {}).get('streak', {}).get('current', 0)
        
        ax4.bar(['Max Consecutive Wins', 'Max Consecutive Losses'], 
                [won_streak, lost_streak], 
                color=['lightgreen', 'lightcoral'], alpha=0.7)
        ax4.set_title('Trading Streaks', fontsize=14, fontweight='bold')
        ax4.set_ylabel('Count', fontsize=12)
        ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path / f'trade_analysis.{save_format}', dpi=dpi, bbox_inches='tight')
    plt.close()

def create_equity_chart(
    strategy,
    output_path: Path,
    save_format: str,
    dpi: int
) -> None:
    """Create equity curve chart"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Get equity curve data
    if hasattr(strategy, 'broker'):
        equity_curve = strategy.broker.get_value()
        
        if hasattr(strategy, 'datas') and strategy.datas:
            data = strategy.datas[0]
            dates = [data.datetime.date(i) for i in range(len(data))]
            
            # Calculate cumulative returns
            initial_value = equity_curve[0]
            cumulative_returns = [(value - initial_value) / initial_value * 100 for value in equity_curve]
            
            # Plot equity curve
            ax.plot(dates, cumulative_returns, linewidth=2, color='green', alpha=0.8)
            ax.fill_between(dates, cumulative_returns, alpha=0.3, color='green')
            
            # Add zero line
            ax.axhline(y=0, color='black', linestyle='-', alpha=0.5)
            
            # Formatting
            ax.set_title('Cumulative Returns (%)', fontsize=16, fontweight='bold')
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel('Cumulative Return (%)', fontsize=12)
            ax.grid(True, alpha=0.3)
            
            # Format x-axis dates
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
            
            # Add final return annotation
            final_return = cumulative_returns[-1]
            ax.annotate(f'Total Return: {final_return:.2f}%', 
                       xy=(dates[-1], final_return), 
                       xytext=(10, 10), textcoords='offset points',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(output_path / f'equity_curve.{save_format}', dpi=dpi, bbox_inches='tight')
    plt.close()

def create_monthly_returns_heatmap(
    strategy,
    output_path: Path,
    save_format: str,
    dpi: int
) -> None:
    """Create monthly returns heatmap"""
    if not hasattr(strategy, 'datas') or not strategy.datas:
        return
    
    # Get monthly returns data
    data = strategy.datas[0]
    dates = [data.datetime.date(i) for i in range(len(data))]
    
    if hasattr(strategy, 'broker'):
        equity_curve = strategy.broker.get_value()
        
        # Calculate returns
        returns = np.diff(equity_curve) / equity_curve[:-1]
        
        # Create DataFrame with dates and returns
        df = pd.DataFrame({
            'date': dates[1:],  # Skip first date since we calculated returns
            'return': returns
        })
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        
        # Resample to monthly returns
        monthly_returns = df.resample('M').apply(lambda x: (1 + x).prod() - 1)
        
        # Create heatmap
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Pivot data for heatmap
        monthly_returns['year'] = monthly_returns.index.year
        monthly_returns['month'] = monthly_returns.index.month
        
        pivot_data = monthly_returns.pivot(index='year', columns='month', values='return')
        
        # Create heatmap
        sns.heatmap(pivot_data * 100, annot=True, fmt='.2f', cmap='RdYlGn', 
                   center=0, cbar_kws={'label': 'Monthly Return (%)'}, ax=ax)
        
        # Formatting
        ax.set_title('Monthly Returns Heatmap (%)', fontsize=16, fontweight='bold')
        ax.set_xlabel('Month', fontsize=12)
        ax.set_ylabel('Year', fontsize=12)
        
        # Set month labels
        month_labels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                       'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        ax.set_xticklabels(month_labels)
        
        plt.tight_layout()
        plt.savefig(output_path / f'monthly_returns_heatmap.{save_format}', dpi=dpi, bbox_inches='tight')
        plt.close()

def create_performance_summary_chart(
    metrics: Dict[str, Any],
    output_path: Path,
    save_format: str,
    dpi: int
) -> None:
    """Create performance summary chart"""
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. Key metrics
    key_metrics = [
        metrics['returns']['total_return_pct'],
        metrics['ratios']['sharpe_ratio'],
        metrics['risk']['max_drawdown_pct'],
        metrics['trades']['win_rate_pct']
    ]
    key_labels = ['Total Return (%)', 'Sharpe Ratio', 'Max DD (%)', 'Win Rate (%)']
    
    bars = ax1.bar(key_labels, key_metrics, color=['green', 'blue', 'red', 'orange'], alpha=0.7)
    ax1.set_title('Key Performance Metrics', fontsize=14, fontweight='bold')
    ax1.set_ylabel('Value', fontsize=12)
    ax1.grid(True, alpha=0.3)
    
    # Add value labels on bars
    for bar, value in zip(bars, key_metrics):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{value:.2f}', ha='center', va='bottom')
    
    # 2. Risk metrics
    risk_metrics = [
        metrics['risk']['volatility_pct'],
        metrics['risk']['var_95'],
        metrics['risk']['cvar_95']
    ]
    risk_labels = ['Volatility (%)', 'VaR (95%)', 'CVaR (95%)']
    
    ax2.bar(risk_labels, risk_metrics, color=['purple', 'brown', 'pink'], alpha=0.7)
    ax2.set_title('Risk Metrics', fontsize=14, fontweight='bold')
    ax2.set_ylabel('Value (%)', fontsize=12)
    ax2.grid(True, alpha=0.3)
    
    # 3. Trade analysis
    trade_metrics = [
        metrics['trades']['total_trades'],
        metrics['trades']['winning_trades'],
        metrics['trades']['losing_trades']
    ]
    trade_labels = ['Total Trades', 'Winning Trades', 'Losing Trades']
    
    ax3.pie(trade_metrics, labels=trade_labels, autopct='%1.1f%%', startangle=90)
    ax3.set_title('Trade Distribution', fontsize=14, fontweight='bold')
    
    # 4. Performance ratios
    ratio_metrics = [
        metrics['ratios']['sortino_ratio'],
        metrics['ratios']['calmar_ratio'],
        metrics['ratios']['information_ratio']
    ]
    ratio_labels = ['Sortino Ratio', 'Calmar Ratio', 'Information Ratio']
    
    ax4.bar(ratio_labels, ratio_metrics, color=['cyan', 'magenta', 'yellow'], alpha=0.7)
    ax4.set_title('Risk-Adjusted Ratios', fontsize=14, fontweight='bold')
    ax4.set_ylabel('Ratio', fontsize=12)
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path / f'performance_summary.{save_format}', dpi=dpi, bbox_inches='tight')
    plt.close()
