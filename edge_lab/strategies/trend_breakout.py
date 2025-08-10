"""
Trend Breakout Strategy

Entry: Long on close > highest close of last lookback
Stop: ATR-based stop loss below entry
Exit: Trailing stop or target
"""

import backtrader as bt
import numpy as np
from typing import Dict, Any
from ..risk.sizing import position_size

class TrendBreakout(bt.Strategy):
    """
    Trend Breakout Strategy
    
    Parameters:
        lookback: Lookback period for breakout calculation
        atr_mult: ATR multiplier for stop loss
        trail_mult: ATR multiplier for trailing stop
        risk_pct: Risk percentage per trade
        target_mult: Target multiplier (ATR-based)
    """
    
    params = (
        ('lookback', 20),
        ('atr_mult', 2.0),
        ('trail_mult', 2.0),
        ('risk_pct', 0.005),
        ('target_mult', 3.0),
        ('risk_gate', None),  # Risk gate instance
    )
    
    def __init__(self):
        # Indicators
        self.highest = bt.indicators.Highest(self.data.close, period=self.params.lookback)
        self.atr = bt.indicators.ATR(self.data, period=14)
        
        # Track positions and orders - use different names to avoid conflicts
        self.order_dict = {}
        self.position_dict = {}
        
        # Risk management - now handled via params
        
    def log(self, txt: str, dt=None):
        """Logging function"""
        dt = dt or self.datas[0].datetime.date(0)
        print(f'{dt.isoformat()}, {txt}')
    
    def next(self):
        """Main strategy logic - called for each bar"""
        # Skip if not enough data
        if len(self.data) < self.params.lookback:
            return
        
        # Get current data
        current_close = self.data.close[0]
        current_high = self.data.high[0]
        current_low = self.data.low[0]
        current_atr = self.atr[0]
        
        # Check for breakout signal
        breakout_signal = current_close > self.highest[-1]  # Close > highest of previous bar
        
        # Check if we can trade (risk gate)
        if self.params.risk_gate:
            allowed, reason = self.params.risk_gate.allow_new_trade(self.data.datetime.datetime(0))
            if not allowed:
                return
        
        # Entry logic
        if breakout_signal and not self.getposition().size:
            # Calculate entry price (next bar execution)
            entry_price = current_close
            
            # Calculate stop loss
            stop_price = entry_price - (self.params.atr_mult * current_atr)
            
            # Calculate target
            target_price = entry_price + (self.params.target_mult * current_atr)
            
            # Calculate position size
            equity = self.broker.getvalue()
            position = position_size(
                equity=equity,
                risk_pct=self.params.risk_pct,
                entry_price=entry_price,
                stop_price=stop_price
            )
            
            # Check if position is allowed by risk gate
            if self.params.risk_gate:
                can_trade, reason = self.params.risk_gate.can_add_position(
                    self.data._name, position, self.data.datetime.datetime(0)
                )
                if not can_trade:
                    self.log(f"Risk gate blocked entry: {reason}")
                    return
            
            # Place bracket order (entry + stop + target)
            if position.shares > 0:
                # Entry order (next bar)
                entry_order = self.buy(
                    size=position.shares,
                    exectype=bt.Order.Market
                )
                
                # Stop loss order
                stop_order = self.sell(
                    size=position.shares,
                    exectype=bt.Order.Stop,
                    price=stop_price,
                    parent=entry_order
                )
                
                # Target order
                target_order = self.sell(
                    size=position.shares,
                    exectype=bt.Order.Limit,
                    price=target_price,
                    parent=entry_order
                )
                
                # Store orders
                self.order_dict[entry_order.ref] = {
                    'type': 'entry',
                    'stop': stop_order,
                    'target': target_order,
                    'entry_price': entry_price,
                    'stop_price': stop_price,
                    'target_price': target_price,
                    'shares': position.shares,
                    'risk_amount': position.risk_amount
                }
                
                self.log(f'BUY CREATE, {entry_price:.2f}, Stop: {stop_price:.2f}, Target: {target_price:.2f}, Shares: {position.shares}')
        
        # Trailing stop logic for existing positions
        if self.getposition().size > 0:
            # Update trailing stop
            new_stop = current_close - (self.params.trail_mult * current_atr)
            
            # Find the active entry order and check if we can move stop up
            for order_ref, order_info in self.order_dict.items():
                if order_info['type'] == 'entry' and order_info.get('stop'):
                    current_stop_price = order_info.get('stop_price', 0)
                    
                    # Only move stop up (for long positions)
                    if new_stop > current_stop_price:
                        # Cancel old stop
                        self.cancel(order_info['stop'])
                        
                        # Place new stop
                        new_stop_order = self.sell(
                            size=order_info['shares'],
                            exectype=bt.Order.Stop,
                            price=new_stop,
                            parent=order_info.get('entry_order')
                        )
                        
                        order_info['stop'] = new_stop_order
                        order_info['stop_price'] = new_stop
                        
                        # Update risk gate
                        if self.params.risk_gate:
                            self.params.risk_gate.update_stop(self.data._name, new_stop)
                        
                        self.log(f'Trailing stop updated: {new_stop:.2f}')
                        break
    
    def notify_order(self, order):
        """Handle order notifications"""
        # Use proper backtrader order status constants
        if order.status in [bt.Order.Submitted, bt.Order.Accepted]:
            return
        
        if order.status in [bt.Order.Completed]:
            if order.isbuy():
                self.log(f'BUY EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                
                # Register position with risk gate
                if self.params.risk_gate and order.ref in self.order_dict:
                    order_info = self.order_dict[order.ref]
                    self.params.risk_gate.register_position(
                        symbol=self.data._name,
                        entry_time=self.data.datetime.datetime(0),
                        entry_price=order.executed.price,
                        stop_price=order_info['stop_price'],
                        shares=order_info['shares'],
                        risk_amount=order_info['risk_amount']
                    )
                    
                    # Store entry order reference
                    order_info['entry_order'] = order
                    
            elif order.issell():
                self.log(f'SELL EXECUTED, {order.executed.price:.2f}, Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}')
                
                # Register exit with risk gate
                if self.params.risk_gate:
                    exit_reason = 'stop' if order == self.order_dict.get(order.ref, {}).get('stop') else 'target'
                    self.params.risk_gate.register_exit(
                        symbol=self.data._name,
                        exit_time=self.data.datetime.datetime(0),
                        exit_price=order.executed.price,
                        exit_reason=exit_reason
                    )
                    
                    # Clean up orders
                    if order.ref in self.order_dict:
                        del self.order_dict[order.ref]
        
        elif order.status in [bt.Order.Canceled, bt.Order.Margin, bt.Order.Rejected]:
            self.log(f'Order Canceled/Margin/Rejected: {order.status}')
    
    def notify_trade(self, trade):
        """Handle trade notifications"""
        if not trade.isclosed:
            return
        
        self.log(f'OPERATION PROFIT, GROSS: {trade.pnl:.2f}, NET: {trade.pnlcomm:.2f}')
    
    def stop(self):
        """Called when strategy stops"""
        self.log(f'Final Portfolio Value: {self.broker.getvalue():.2f}')
        
        # Log final risk summary
        if self.params.risk_gate:
            risk_summary = self.params.risk_gate.get_risk_summary()
            self.log(f'Final Risk Summary: {risk_summary}')
