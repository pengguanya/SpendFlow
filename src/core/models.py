"""Data models for expense tracking."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class Transaction:
    """Standardized transaction model."""
    date: datetime
    amount: float
    description: str
    category: str
    source: str
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Validate transaction data."""
        if self.amount == 0:
            raise ValueError("Transaction amount cannot be zero")
        if not self.description:
            raise ValueError("Transaction description cannot be empty")

