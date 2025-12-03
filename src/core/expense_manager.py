"""Core expense management and analysis engine."""

import pandas as pd
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from fuzzywuzzy import fuzz
from .models import Transaction


class ExpenseManager:
    """Manages expense data loading, filtering, and analysis."""
    
    def __init__(self):
        """Initialize expense manager."""
        self._transactions: pd.DataFrame = pd.DataFrame()
        self._sbb_bookings: pd.DataFrame = pd.DataFrame()
        self._reka_transactions: pd.DataFrame = pd.DataFrame()
    
    def load_all(self, file_paths: Dict[str, str]):
        """
        Load data from all sources.
        
        Args:
            file_paths: Dictionary mapping source names to file paths
                       e.g., {'sbb': 'data/sbb_bookings.csv', 'reka': 'data/Transaction.pdf'}
        """
        from ..ingestion.factory import LoaderFactory
        
        factory = LoaderFactory()
        all_dataframes = []
        
        for source_name, file_path in file_paths.items():
            try:
                loader = factory.get_loader(file_path)
                df = loader.load(file_path)
                all_dataframes.append(df)
                
                # Store source-specific dataframes
                if source_name.lower() == 'sbb':
                    self._sbb_bookings = df.copy()
                elif source_name.lower() == 'reka':
                    self._reka_transactions = df.copy()
            except Exception as e:
                print(f"Warning: Failed to load {source_name} from {file_path}: {e}")
        
        if all_dataframes:
            self._transactions = pd.concat(all_dataframes, ignore_index=True)
            # Sort by date
            self._transactions = self._transactions.sort_values('date').reset_index(drop=True)
        else:
            self._transactions = pd.DataFrame()
    
    def filter_data(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
        categories: Optional[List[str]] = None,
        sources: Optional[List[str]] = None,
        description_contains: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Filter transactions based on various criteria.
        
        Args:
            start_date: Filter transactions from this date onwards
            end_date: Filter transactions up to this date
            min_amount: Minimum transaction amount (absolute value)
            max_amount: Maximum transaction amount (absolute value)
            categories: List of categories to include
            sources: List of sources to include
            description_contains: Filter by description containing this string
            
        Returns:
            Filtered DataFrame
        """
        df = self._transactions.copy()
        
        if df.empty:
            return df
        
        # Date filters
        if start_date:
            df = df[df['date'] >= start_date]
        if end_date:
            df = df[df['date'] <= end_date]
        
        # Amount filters (use absolute value for expenses)
        if min_amount is not None:
            df = df[df['amount'].abs() >= min_amount]
        if max_amount is not None:
            df = df[df['amount'].abs() <= max_amount]
        
        # Category filter
        if categories:
            df = df[df['category'].isin(categories)]
        
        # Source filter
        if sources:
            df = df[df['source'].isin(sources)]
        
        # Description filter
        if description_contains:
            df = df[df['description'].str.contains(description_contains, case=False, na=False)]
        
        return df.reset_index(drop=True)
    
    def get_statistics(self, df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        """
        Calculate statistics for transactions.
        
        Args:
            df: DataFrame to analyze (uses all transactions if None)
            
        Returns:
            Dictionary with statistics
        """
        if df is None:
            df = self._transactions
        
        if df.empty:
            return {
                'total_count': 0,
                'total_amount': 0.0,
                'average_amount': 0.0,
                'min_amount': 0.0,
                'max_amount': 0.0,
                'total_expenses': 0.0,
                'total_income': 0.0,
            }
        
        expenses = df[df['amount'] < 0]
        income = df[df['amount'] > 0]
        
        return {
            'total_count': len(df),
            'total_amount': df['amount'].sum(),
            'average_amount': df['amount'].mean(),
            'median_amount': df['amount'].median(),
            'min_amount': df['amount'].min(),
            'max_amount': df['amount'].max(),
            'total_expenses': abs(expenses['amount'].sum()) if not expenses.empty else 0.0,
            'total_income': income['amount'].sum() if not income.empty else 0.0,
            'expense_count': len(expenses),
            'income_count': len(income),
        }
    
    def get_time_series(
        self,
        period: str = 'month',
        df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        """
        Get time series data aggregated by period.
        
        Args:
            period: 'day', 'week', 'month', 'quarter', 'year'
            df: DataFrame to analyze (uses all transactions if None)
            
        Returns:
            DataFrame with aggregated data
        """
        if df is None:
            df = self._transactions
        
        if df.empty:
            return pd.DataFrame()
        
        # Map user-friendly period names to pandas frequency codes
        period_map = {
            'day': 'D',
            'week': 'W',
            'month': 'M',
            'quarter': 'Q',
            'year': 'Y'
        }
        
        pandas_freq = period_map.get(period.lower(), 'M')  # Default to monthly
        
        df = df.copy()
        df['period'] = df['date'].dt.to_period(pandas_freq)
        
        grouped = df.groupby('period').agg({
            'amount': ['sum', 'count', 'mean'],
        }).reset_index()
        
        grouped.columns = ['period', 'total_amount', 'count', 'average_amount']
        grouped['period'] = grouped['period'].astype(str)
        
        return grouped
    
    def get_category_breakdown(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Get breakdown by category.
        
        Args:
            df: DataFrame to analyze (uses all transactions if None)
            
        Returns:
            DataFrame with category statistics
        """
        if df is None:
            df = self._transactions
        
        if df.empty:
            return pd.DataFrame()
        
        grouped = df.groupby('category').agg({
            'amount': ['sum', 'count', 'mean'],
        }).reset_index()
        
        grouped.columns = ['category', 'total_amount', 'count', 'average_amount']
        grouped = grouped.sort_values('total_amount', ascending=False)
        
        return grouped
    
    def get_source_breakdown(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Get breakdown by source.
        
        Args:
            df: DataFrame to analyze (uses all transactions if None)
            
        Returns:
            DataFrame with source statistics
        """
        if df is None:
            df = self._transactions
        
        if df.empty:
            return pd.DataFrame()
        
        grouped = df.groupby('source').agg({
            'amount': ['sum', 'count', 'mean'],
        }).reset_index()
        
        grouped.columns = ['source', 'total_amount', 'count', 'average_amount']
        grouped = grouped.sort_values('total_amount', ascending=False)
        
        return grouped
    
    def find_outliers(self, df: Optional[pd.DataFrame] = None, method: str = 'iqr') -> pd.DataFrame:
        """
        Find outlier transactions.
        
        Args:
            df: DataFrame to analyze (uses all transactions if None)
            method: 'iqr' (interquartile range) or 'zscore'
            
        Returns:
            DataFrame with outlier transactions
        """
        if df is None:
            df = self._transactions
        
        if df.empty:
            return pd.DataFrame()
        
        amounts = df['amount'].abs()
        
        if method == 'iqr':
            Q1 = amounts.quantile(0.25)
            Q3 = amounts.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = df[(amounts < lower_bound) | (amounts > upper_bound)]
        else:  # zscore
            mean = amounts.mean()
            std = amounts.std()
            if std > 0:
                z_scores = (amounts - mean) / std
                outliers = df[z_scores.abs() > 2]
            else:
                outliers = pd.DataFrame()
        
        return outliers.reset_index(drop=True)
    
    def reconcile_sbb_reka(
        self,
        amount_tolerance: float = 0.1,
        date_tolerance_days: int = 7
    ) -> pd.DataFrame:
        """
        Reconcile SBB bookings with Reka transactions.
        
        Args:
            amount_tolerance: Maximum difference in amount for matching
            date_tolerance_days: Maximum days difference for matching
            
        Returns:
            DataFrame with reconciliation results
        """
        if self._sbb_bookings.empty or self._reka_transactions.empty:
            return pd.DataFrame()
        
        matches = []
        unmatched_sbb = []
        unmatched_reka = []
        
        # Get SBB expenses (should be negative)
        sbb_expenses = self._sbb_bookings.copy()
        sbb_expenses['amount'] = -sbb_expenses['amount'].abs()  # Make negative
        
        # Get Reka expenses (already negative)
        reka_expenses = self._reka_transactions[self._reka_transactions['amount'] < 0].copy()
        
        # Try to match each SBB booking with Reka transaction
        matched_reka_indices = set()
        
        for idx_sbb, sbb_row in sbb_expenses.iterrows():
            best_match = None
            best_score = 0
            
            sbb_amount = abs(sbb_row['amount'])
            sbb_date = sbb_row['date']
            
            for idx_reka, reka_row in reka_expenses.iterrows():
                if idx_reka in matched_reka_indices:
                    continue
                
                reka_amount = abs(reka_row['amount'])
                reka_date = reka_row['date']
                
                # Check amount match
                amount_diff = abs(sbb_amount - reka_amount)
                if amount_diff > amount_tolerance:
                    continue
                
                # Check date match
                date_diff = abs((sbb_date - reka_date).days)
                if date_diff > date_tolerance_days:
                    continue
                
                # Calculate match score (lower is better)
                amount_score = 1.0 / (1.0 + amount_diff)
                date_score = 1.0 / (1.0 + date_diff)
                
                # Check description similarity
                desc_score = fuzz.ratio(
                    str(sbb_row.get('description', '')),
                    str(reka_row.get('description', ''))
                ) / 100.0
                
                total_score = amount_score * 0.5 + date_score * 0.3 + desc_score * 0.2
                
                if total_score > best_score:
                    best_score = total_score
                    best_match = (idx_reka, reka_row, amount_diff, date_diff)
            
            if best_match:
                idx_reka, reka_row, amount_diff, date_diff = best_match
                matches.append({
                    'sbb_date': sbb_row['date'],
                    'sbb_amount': sbb_amount,
                    'sbb_description': sbb_row['description'],
                    'reka_date': reka_row['date'],
                    'reka_amount': abs(reka_row['amount']),
                    'reka_description': reka_row['description'],
                    'amount_diff': amount_diff,
                    'date_diff_days': date_diff,
                    'match_score': best_score,
                    'status': 'Matched',
                })
                matched_reka_indices.add(idx_reka)
            else:
                unmatched_sbb.append({
                    'sbb_date': sbb_row['date'],
                    'sbb_amount': sbb_amount,
                    'sbb_description': sbb_row['description'],
                    'status': 'Unmatched',
                })
        
        # Find unmatched Reka transactions
        for idx_reka, reka_row in reka_expenses.iterrows():
            if idx_reka not in matched_reka_indices:
                # Check if it might be SBB-related
                desc_lower = str(reka_row.get('description', '')).lower()
                is_sbb_related = 'sbb' in desc_lower
                
                unmatched_reka.append({
                    'reka_date': reka_row['date'],
                    'reka_amount': abs(reka_row['amount']),
                    'reka_description': reka_row['description'],
                    'is_sbb_related': is_sbb_related,
                    'status': 'Unmatched',
                })
        
        # Combine results
        result_df = pd.DataFrame(matches)
        if unmatched_sbb:
            unmatched_sbb_df = pd.DataFrame(unmatched_sbb)
            result_df = pd.concat([result_df, unmatched_sbb_df], ignore_index=True)
        if unmatched_reka:
            unmatched_reka_df = pd.DataFrame(unmatched_reka)
            result_df = pd.concat([result_df, unmatched_reka_df], ignore_index=True)
        
        return result_df
    
    @property
    def transactions(self) -> pd.DataFrame:
        """Get all transactions."""
        return self._transactions.copy()
    
    @property
    def sbb_bookings(self) -> pd.DataFrame:
        """Get SBB bookings."""
        return self._sbb_bookings.copy()
    
    @property
    def reka_transactions(self) -> pd.DataFrame:
        """Get Reka transactions."""
        return self._reka_transactions.copy()

