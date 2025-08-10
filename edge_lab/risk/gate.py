"""
Risk gate for enforcing risk management rules
"""

import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from .sizing import PositionSize

logger = logging.getLogger(__name__)

@dataclass
class RiskLimits:
    """Risk management limits"""
    per_trade_risk: float = 0.005  # 0.5%
    max_open_risk: float = 0.02    # 2%
    daily_loss_limit: float = 0.01 # 1%
    weekly_loss_limit: float = 0.03 # 3%

@dataclass
class Trade:
    """Trade information for risk tracking"""
    symbol: str
    entry_time: datetime
    entry_price: float
    stop_price: float
    shares: int
    risk_amount: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    exit_reason: Optional[str] = None

@dataclass
class RiskState:
    """Current risk state"""
    start_of_day_equity: float = 0.0
    start_of_week_equity: float = 0.0
    current_equity: float = 0.0
    open_positions: Dict[str, Trade] = field(default_factory=dict)
    daily_pnl: float = 0.0
    weekly_pnl: float = 0.0
    last_session_date: Optional[date] = None
    last_week_start: Optional[date] = None
    blocked_until: Optional[datetime] = None
    block_reason: Optional[str] = None

class RiskGate:
    """Risk management gate for enforcing trading rules"""
    
    def __init__(self, limits: RiskLimits, initial_equity: float):
        self.limits = limits
        self.state = RiskState()
        self.state.current_equity = initial_equity
        self.state.start_of_day_equity = initial_equity
        self.state.start_of_week_equity = initial_equity
        
        # Track all trades for reporting
        self.all_trades: List[Trade] = []
        
        logger.info(f"Risk gate initialized with equity: {initial_equity}")
    
    def update_equity(self, equity: float, dt: datetime) -> None:
        """
        Update current equity and check for new sessions
        
        Args:
            equity: Current account equity
            dt: Current datetime
        """
        old_equity = self.state.current_equity
        self.state.current_equity = equity
        
        # Calculate P&L
        pnl = equity - old_equity
        self.state.daily_pnl += pnl
        self.state.weekly_pnl += pnl
        
        # Check for new session
        current_date = dt.date()
        
        # New day
        if self.state.last_session_date != current_date:
            if self.state.last_session_date is not None:
                logger.info(f"New session: {current_date}, Daily P&L: {self.state.daily_pnl:.2f}")
            
            self.state.start_of_day_equity = equity
            self.state.daily_pnl = 0.0
            self.state.last_session_date = current_date
            
            # Check daily loss limit
            if self.state.start_of_day_equity > 0:
                daily_loss_pct = abs(self.state.daily_pnl) / self.state.start_of_day_equity
                if daily_loss_pct >= self.limits.daily_loss_limit:
                    self._block_trading(
                        dt + timedelta(days=1),
                        f"Daily loss limit {daily_loss_pct:.4f} exceeded"
                    )
        
        # New week (Monday)
        week_start = current_date - timedelta(days=current_date.weekday())
        if self.state.last_week_start != week_start:
            if self.state.last_week_start is not None:
                logger.info(f"New week: {week_start}, Weekly P&L: {self.state.weekly_pnl:.2f}")
            
            self.state.start_of_week_equity = equity
            self.state.weekly_pnl = 0.0
            self.state.last_week_start = week_start
            
            # Check weekly loss limit
            if self.state.start_of_week_equity > 0:
                weekly_loss_pct = abs(self.state.weekly_pnl) / self.state.start_of_week_equity
                if weekly_loss_pct >= self.limits.weekly_loss_limit:
                    # Block until next Monday
                    next_monday = week_start + timedelta(days=7)
                    self._block_trading(
                        datetime.combine(next_monday, datetime.min.time()),
                        f"Weekly loss limit {weekly_loss_pct:.4f} exceeded"
                    )
    
    def allow_new_trade(self, dt: datetime) -> Tuple[bool, str]:
        """
        Check if new trades are allowed
        
        Args:
            dt: Current datetime
        
        Returns:
            Tuple of (allowed, reason)
        """
        # Check if trading is blocked
        if self.state.blocked_until and dt < self.state.blocked_until:
            return False, f"Trading blocked: {self.state.block_reason}"
        
        # Clear block if expired
        if self.state.blocked_until and dt >= self.state.blocked_until:
            self.state.blocked_until = None
            self.state.block_reason = None
            logger.info("Trading block expired")
        
        return True, "Trading allowed"
    
    def can_add_position(
        self, 
        symbol: str, 
        position: PositionSize, 
        dt: datetime
    ) -> Tuple[bool, str]:
        """
        Check if a new position can be added
        
        Args:
            symbol: Trading symbol
            position: Position size details
            dt: Current datetime
        
        Returns:
            Tuple of (allowed, reason)
        """
        # Check if trading is allowed
        allowed, reason = self.allow_new_trade(dt)
        if not allowed:
            return False, reason
        
        # Check if symbol already has a position
        if symbol in self.state.open_positions:
            return False, f"Position already exists for {symbol}"
        
        # Check per-trade risk limit
        if position.actual_risk_pct > self.limits.per_trade_risk:
            return False, f"Per-trade risk {position.actual_risk_pct:.4f} exceeds limit {self.limits.per_trade_risk:.4f}"
        
        # Check total open risk
        total_open_risk = sum(trade.risk_amount for trade in self.state.open_positions.values())
        total_open_risk += position.risk_amount
        
        if self.state.current_equity > 0:
            total_open_risk_pct = total_open_risk / self.state.current_equity
            if total_open_risk_pct > self.limits.max_open_risk:
                return False, f"Total open risk {total_open_risk_pct:.4f} exceeds limit {self.limits.max_open_risk:.4f}"
        
        return True, "Position allowed"
    
    def register_position(
        self, 
        symbol: str, 
        entry_time: datetime, 
        entry_price: float, 
        stop_price: float, 
        shares: int, 
        risk_amount: float
    ) -> None:
        """
        Register a new position
        
        Args:
            symbol: Trading symbol
            entry_time: Entry time
            entry_price: Entry price
            stop_price: Stop loss price
            shares: Number of shares
            risk_amount: Risk amount
        """
        trade = Trade(
            symbol=symbol,
            entry_time=entry_time,
            entry_price=entry_price,
            stop_price=stop_price,
            shares=shares,
            risk_amount=risk_amount
        )
        
        self.state.open_positions[symbol] = trade
        self.all_trades.append(trade)
        
        logger.info(f"Position opened: {symbol} {shares} shares at {entry_price:.2f}, risk: {risk_amount:.2f}")
    
    def register_exit(
        self, 
        symbol: str, 
        exit_time: datetime, 
        exit_price: float, 
        exit_reason: str
    ) -> None:
        """
        Register position exit
        
        Args:
            symbol: Trading symbol
            exit_time: Exit time
            exit_price: Exit price
            exit_reason: Reason for exit
        """
        if symbol not in self.state.open_positions:
            logger.warning(f"Attempted to exit non-existent position: {symbol}")
            return
        
        trade = self.state.open_positions[symbol]
        trade.exit_time = exit_time
        trade.exit_price = exit_price
        trade.exit_reason = exit_reason
        
        # Calculate P&L
        if trade.shares > 0:
            trade.pnl = (exit_price - trade.entry_price) * trade.shares
        else:
            trade.pnl = (trade.entry_price - exit_price) * abs(trade.shares)
        
        # Remove from open positions
        del self.state.open_positions[symbol]
        
        logger.info(f"Position closed: {symbol} at {exit_price:.2f}, P&L: {trade.pnl:.2f}, reason: {exit_reason}")
    
    def update_stop(self, symbol: str, new_stop: float) -> None:
        """
        Update stop loss for a position
        
        Args:
            symbol: Trading symbol
            new_stop: New stop loss price
        """
        if symbol in self.state.open_positions:
            old_stop = self.state.open_positions[symbol].stop_price
            self.state.open_positions[symbol].stop_price = new_stop
            
            # Recalculate risk amount
            old_risk = self.state.open_positions[symbol].risk_amount
            shares = self.state.open_positions[symbol].shares
            entry_price = self.state.open_positions[symbol].entry_price
            
            if shares > 0:  # Long position
                new_risk = abs(entry_price - new_stop) * shares
            else:  # Short position
                new_risk = abs(new_stop - entry_price) * abs(shares)
            
            self.state.open_positions[symbol].risk_amount = new_risk
            
            logger.info(f"Stop updated for {symbol}: {old_stop:.2f} -> {new_stop:.2f}, risk: {old_risk:.2f} -> {new_risk:.2f}")
    
    def get_risk_summary(self) -> Dict:
        """
        Get current risk summary
        
        Returns:
            Dictionary with risk metrics
        """
        total_open_risk = sum(trade.risk_amount for trade in self.state.open_positions.values())
        total_open_risk_pct = total_open_risk / self.state.current_equity if self.state.current_equity > 0 else 0
        
        return {
            "current_equity": self.state.current_equity,
            "open_positions": len(self.state.open_positions),
            "total_open_risk": total_open_risk,
            "total_open_risk_pct": total_open_risk_pct,
            "daily_pnl": self.state.daily_pnl,
            "weekly_pnl": self.state.weekly_pnl,
            "daily_pnl_pct": self.state.daily_pnl / self.state.start_of_day_equity if self.state.start_of_day_equity > 0 else 0,
            "weekly_pnl_pct": self.state.weekly_pnl / self.state.start_of_week_equity if self.state.start_of_week_equity > 0 else 0,
            "blocked_until": self.state.blocked_until,
            "block_reason": self.state.block_reason
        }
    
    def _block_trading(self, until: datetime, reason: str) -> None:
        """
        Block trading until specified time
        
        Args:
            until: Time until which trading is blocked
            reason: Reason for blocking
        """
        self.state.blocked_until = until
        self.state.block_reason = reason
        logger.warning(f"Trading blocked until {until}: {reason}")
