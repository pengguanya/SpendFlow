"""Base classes for data loaders."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
import pandas as pd


class DataLoader(ABC):
    """Abstract base class for all data loaders."""
    
    @abstractmethod
    def load(self, file_path: str) -> pd.DataFrame:
        """
        Load data from a file and return a standardized DataFrame.
        
        Args:
            file_path: Path to the data file
            
        Returns:
            DataFrame with standardized columns:
            - date: Transaction date
            - amount: Transaction amount (float)
            - description: Transaction description
            - category: Transaction category
            - source: Source system (e.g., 'SBB', 'Reka')
            - metadata: Additional metadata as dict
        """
        pass
    
    @abstractmethod
    def can_load(self, file_path: str) -> bool:
        """
        Check if this loader can handle the given file.
        
        Args:
            file_path: Path to the file to check
            
        Returns:
            True if this loader can handle the file
        """
        pass
    
    def normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize a DataFrame to standard format.
        
        Args:
            df: DataFrame with raw data
            
        Returns:
            Normalized DataFrame with standard columns
        """
        # Ensure required columns exist
        required_cols = ['date', 'amount', 'description', 'category', 'source']
        for col in required_cols:
            if col not in df.columns:
                df[col] = None
        
        # Ensure date is datetime
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
        
        # Ensure amount is float
        if 'amount' in df.columns:
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        
        # Ensure metadata column exists
        if 'metadata' not in df.columns:
            df['metadata'] = None
        
        return df

