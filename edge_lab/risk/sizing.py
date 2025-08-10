"""
Position sizing utilities for risk management
"""

import math
from typing import Optional
from dataclasses import dataclass

@dataclass
class PositionSize:
    """Position size calculation result"""
    shares: int
    risk_amount: float
    actual_risk_pct: float
    entry_price: float
    stop_price: float
    equity: float

def position_size(
    equity: float,
    risk_pct: float,
    entry_price: float,
    stop_price: float,
    min_shares: int = 1
) -> PositionSize:
    """
    Calculate position size based on risk percentage
    
    Args:
        equity: Account equity
        risk_pct: Risk percentage (0.0 to 1.0)
        entry_price: Entry price
        stop_price: Stop loss price
        min_shares: Minimum shares to trade
    
    Returns:
        PositionSize object with sizing details
    
    Raises:
        ValueError: If parameters are invalid
    """
    if equity <= 0:
        raise ValueError("Equity must be positive")
    
    if risk_pct <= 0 or risk_pct > 1:
        raise ValueError("Risk percentage must be between 0 and 1")
    
    if entry_price <= 0:
        raise ValueError("Entry price must be positive")
    
    if stop_price <= 0:
        raise ValueError("Stop price must be positive")
    
    # Calculate risk per share
    risk_per_share = abs(entry_price - stop_price)
    if risk_per_share == 0:
        raise ValueError("Entry and stop prices cannot be the same")
    
    # Calculate target risk amount
    target_risk_amount = equity * risk_pct
    
    # Calculate shares needed
    shares = math.floor(target_risk_amount / risk_per_share)
    
    # Apply minimum shares constraint
    shares = max(shares, min_shares)
    
    # Calculate actual risk amount and percentage
    actual_risk_amount = shares * risk_per_share
    actual_risk_pct = actual_risk_amount / equity
    
    return PositionSize(
        shares=shares,
        risk_amount=actual_risk_amount,
        actual_risk_pct=actual_risk_pct,
        entry_price=entry_price,
        stop_price=stop_price,
        equity=equity
    )

def validate_position_size(
    position: PositionSize,
    max_risk_pct: float,
    max_position_value_pct: float = 0.1
) -> tuple[bool, str]:
    """
    Validate position size against risk limits
    
    Args:
        position: PositionSize object
        max_risk_pct: Maximum allowed risk percentage
        max_position_value_pct: Maximum position value as percentage of equity
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check risk percentage
    if position.actual_risk_pct > max_risk_pct:
        return False, f"Risk {position.actual_risk_pct:.4f} exceeds limit {max_risk_pct:.4f}"
    
    # Check position value
    position_value = position.shares * position.entry_price
    position_value_pct = position_value / position.equity
    
    if position_value_pct > max_position_value_pct:
        return False, f"Position value {position_value_pct:.4f} exceeds limit {max_position_value_pct:.4f}"
    
    return True, ""

def calculate_margin_requirement(
    shares: int,
    entry_price: float,
    margin_rate: float = 0.5
) -> float:
    """
    Calculate margin requirement for position
    
    Args:
        shares: Number of shares
        entry_price: Entry price
        margin_rate: Margin rate (0.0 to 1.0)
    
    Returns:
        Required margin amount
    """
    position_value = shares * entry_price
    return position_value * margin_rate

def adjust_for_margin(
    equity: float,
    risk_pct: float,
    entry_price: float,
    stop_price: float,
    margin_rate: float = 0.5,
    existing_margin: float = 0.0
) -> PositionSize:
    """
    Calculate position size considering margin requirements
    
    Args:
        equity: Account equity
        risk_pct: Risk percentage
        entry_price: Entry price
        stop_price: Stop loss price
        margin_rate: Margin rate
        existing_margin: Existing margin usage
    
    Returns:
        Adjusted PositionSize object
    """
    # Calculate base position size
    base_position = position_size(equity, risk_pct, entry_price, stop_price)
    
    # Calculate required margin
    required_margin = calculate_margin_requirement(
        base_position.shares, entry_price, margin_rate
    )
    
    # Check if we have enough margin
    available_margin = equity - existing_margin
    if required_margin <= available_margin:
        return base_position
    
    # Reduce position size to fit margin
    max_shares = math.floor(available_margin / (entry_price * margin_rate))
    if max_shares < 1:
        return PositionSize(
            shares=0,
            risk_amount=0.0,
            actual_risk_pct=0.0,
            entry_price=entry_price,
            stop_price=stop_price,
            equity=equity
        )
    
    # Recalculate with reduced shares
    risk_per_share = abs(entry_price - stop_price)
    actual_risk_amount = max_shares * risk_per_share
    actual_risk_pct = actual_risk_amount / equity
    
    return PositionSize(
        shares=max_shares,
        risk_amount=actual_risk_amount,
        actual_risk_pct=actual_risk_pct,
        entry_price=entry_price,
        stop_price=stop_price,
        equity=equity
    )
