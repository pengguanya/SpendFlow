"""SBB bookings CSV loader."""

import pandas as pd
from typing import Dict, Any
from .base import DataLoader


class SBBLoader(DataLoader):
    """Loader for SBB bookings CSV files."""
    
    def can_load(self, file_path: str) -> bool:
        """Check if file is an SBB CSV."""
        return file_path.endswith('.csv') and 'sbb' in file_path.lower()
    
    def load(self, file_path: str) -> pd.DataFrame:
        """
        Load SBB bookings CSV file.
        
        Expected columns:
        - Preis: Price in CHF
        - Reisedatum: Travel date (DD.MM.YYYY)
        - Strecke: Route description
        - Tarif: Ticket type
        - Bestelldatum: Order date
        - Bestellnummer: Order number
        """
        # Read CSV with proper encoding
        df = pd.read_csv(file_path, encoding='utf-8')
        
        # Map columns to standard format
        result = pd.DataFrame()
        
        # Parse date (DD.MM.YYYY format)
        result['date'] = pd.to_datetime(df['Reisedatum'], format='%d.%m.%Y', errors='coerce')
        
        # Parse amount (replace comma with dot for decimal)
        result['amount'] = df['Preis'].astype(str).str.replace(',', '.').astype(float)
        
        # Create description from route and ticket type
        result['description'] = df['Strecke'].fillna('') + ' (' + df['Tarif'].fillna('') + ')'
        
        # Set category
        result['category'] = 'Transport'
        
        # Set source
        result['source'] = 'SBB'
        
        # Store metadata
        result['metadata'] = df.apply(lambda row: {
            'order_number': str(row.get('Bestellnummer', '')),
            'order_date': str(row.get('Bestelldatum', '')),
            'ticket_type': str(row.get('Tarif', '')),
            'route': str(row.get('Strecke', '')),
            'via': str(row.get('Via (optional)', '')),
            'payment_method': str(row.get('Zahlungsmittel', '')),
        }, axis=1)
        
        # Remove rows with invalid dates or amounts
        result = result.dropna(subset=['date', 'amount'])
        
        return self.normalize_dataframe(result)

