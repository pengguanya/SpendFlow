"""Reka transaction PDF loader."""

import pdfplumber
import pandas as pd
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from .base import DataLoader


class RekaLoader(DataLoader):
    """Loader for Reka transaction PDF files."""
    
    def can_load(self, file_path: str) -> bool:
        """Check if file is a Reka PDF."""
        return file_path.endswith('.pdf') and 'transaction' in file_path.lower()
    
    def load(self, file_path: str) -> pd.DataFrame:
        """
        Load Reka transaction PDF file.
        
        Extracts transaction data from PDF text.
        """
        transactions = []
        
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    page_transactions = self._parse_page(text)
                    transactions.extend(page_transactions)
        
        if not transactions:
            return pd.DataFrame(columns=['date', 'amount', 'description', 'category', 'source', 'metadata'])
        
        # Create DataFrame
        df = pd.DataFrame(transactions)
        
        return self.normalize_dataframe(df)
    
    def _parse_page(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse a page of text to extract transactions.
        
        Expected format:
        Date Posting text Card Charge Credit Balance
        DD.MM.YYYY Description Main card XX.XX XX.XX XX.XX
        
        Format variations:
        - Date Description Charge Balance (2 amounts)
        - Date Description Charge Credit Balance (3 amounts)
        """
        transactions = []
        lines = text.split('\n')
        
        # Date pattern: DD.MM.YYYY at start of line
        date_pattern = r'^(\d{2}\.\d{2}\.\d{4})'
        # Amount pattern: numbers with decimal (X.XX or X,XXX.XX format)
        amount_pattern = r'(\d{1,3}(?:[.,]\d{3})*[.,]\d{2})'
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip header lines and empty lines
            if not line or ('Date' in line and 'Posting' in line) or 'Page' in line:
                i += 1
                continue
            
            # Look for date at start of line
            date_match = re.match(date_pattern, line)
            if date_match:
                date_str = date_match.group(1)
                
                # Remove date from line before extracting amounts to avoid matching date as amount
                line_without_date = re.sub(date_pattern, '', line, count=1)
                
                # Extract all amounts from the line (excluding date)
                amounts = re.findall(amount_pattern, line_without_date)
                
                # Remove date and amounts to get description
                desc_line = re.sub(date_pattern, '', line)
                desc_line = re.sub(amount_pattern, '', desc_line)
                desc_line = re.sub(r'\s+', ' ', desc_line).strip()
                
                # Remove common words like "Main card"
                desc_line = re.sub(r'\bMain card\b', '', desc_line, flags=re.IGNORECASE)
                desc_line = desc_line.strip()
                
                # Check next lines for continuation of description
                j = i + 1
                while j < len(lines) and j < i + 5:
                    next_line = lines[j].strip()
                    # Skip empty lines
                    if not next_line:
                        j += 1
                        continue
                    
                    # If next line doesn't start with date, it's continuation
                    if not re.match(date_pattern, next_line):
                        # Check if it has amounts (might be balance continuation)
                        next_amounts = re.findall(amount_pattern, next_line)
                        if not next_amounts:
                            # Pure description continuation
                            desc_part = next_line.strip()
                            if desc_part and desc_part.lower() not in [
                                'see following page for sequel',
                                'schweizer reisekasse',
                                'caisse suisse',
                                'cassa svizzera',
                                ''
                            ]:
                                desc_line += ' ' + desc_part
                        else:
                            # Line has amounts - might be continuation or new transaction
                            # If it's just amounts (balance), skip it
                            desc_part = re.sub(amount_pattern, '', next_line).strip()
                            if desc_part and len(desc_part) > 3:
                                desc_line += ' ' + desc_part
                    else:
                        break
                    j += 1
                
                # Process amounts
                # Format: Date Description [Card] Charge [Credit] Balance
                # We want Charge (expense, negative) or Credit (income, positive)
                amount = None
                charge = None
                credit = None
                
                if len(amounts) >= 1:
                    # Parse amounts
                    parsed_amounts = []
                    for amt_str in amounts:
                        try:
                            amt = float(amt_str.replace(',', '.'))
                            parsed_amounts.append(amt)
                        except ValueError:
                            pass
                    
                    if len(parsed_amounts) >= 1:
                        # First amount is usually Charge (expense)
                        charge = parsed_amounts[0]
                        
                        # If there are 2+ amounts, second might be Credit or Balance
                        # If there are 3 amounts: Charge, Credit, Balance
                        # If there are 2 amounts: Charge, Balance (or Credit, Balance)
                        
                        if len(parsed_amounts) >= 2:
                            # Check if second amount is credit (income) or balance
                            # If charge > 0 and we have a second amount, it's likely balance
                            # But if charge is 0 and second is positive, it might be credit
                            second = parsed_amounts[1]
                            
                            # Heuristic: if charge is significant, use it as expense
                            # If charge is 0 or very small, second might be credit
                            if charge > 0.01:
                                amount = -charge  # Expense is negative
                            elif second > 0.01:
                                credit = second
                                amount = credit  # Income is positive
                        else:
                            # Only one amount - use as charge (expense)
                            if charge > 0.01:
                                amount = -charge
                
                # Create transaction if we have date and amount
                if amount is not None and abs(amount) > 0.01:
                    description = desc_line if desc_line else 'Unknown'
                    
                    # Try to infer category from description
                    category = self._infer_category(description)
                    
                    # Parse date to datetime
                    try:
                        parsed_date = pd.to_datetime(date_str, format='%d.%m.%Y', errors='coerce')
                    except Exception:
                        parsed_date = pd.NaT
                    
                    transactions.append({
                        'date': parsed_date,
                        'amount': amount,
                        'description': description,
                        'category': category,
                        'source': 'Reka',
                        'metadata': {
                            'raw_line': line,
                            'charge': charge,
                            'credit': credit,
                        }
                    })
                
                i = j if j > i + 1 else i + 1
            else:
                i += 1
        
        return transactions
    
    def _infer_category(self, description: str) -> str:
        """Infer category from transaction description."""
        desc_lower = description.lower()
        
        # Transport keywords
        if any(keyword in desc_lower for keyword in ['sbb', 'train', 'zug', 'bus', 'tram', 'transport']):
            return 'Transport'
        
        # Food keywords
        if any(keyword in desc_lower for keyword in ['restaurant', 'food', 'essen', 'coop', 'migros', 'supermarket']):
            return 'Food'
        
        # Shopping keywords
        if any(keyword in desc_lower for keyword in ['shop', 'store', 'kauf', 'einkauf']):
            return 'Shopping'
        
        # Default
        return 'Other'

