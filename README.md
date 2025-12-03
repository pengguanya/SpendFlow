# SpendFlow - Expense Tracking and Analysis System

A modular, flexible expense tracking and analysis system built with Python and Streamlit. SpendFlow helps you analyze expenses from multiple sources (SBB bookings, Reka transactions, etc.) with powerful filtering, reconciliation, and visualization capabilities.

## Features

- **Multi-Source Data Ingestion**: Load data from CSV files (SBB bookings) and PDF files (Reka transactions)
- **Flexible Filtering**: Filter by date range, amount thresholds, categories, sources, and description text
- **Comprehensive Analysis**:
  - Overview statistics (total, average, min/max amounts)
  - Time series analysis (daily, weekly, monthly, quarterly, yearly)
  - Category and source breakdowns
  - Distribution analysis
  - Outlier detection (IQR and Z-score methods)
- **Reconciliation**: Cross-check SBB bookings against Reka transactions with configurable matching tolerance
- **Interactive Dashboard**: Beautiful, interactive visualizations using Plotly
- **Export Capabilities**: Download data as CSV or Excel files
- **Modular Architecture**: Easy to extend with new data sources and analysis features

## Installation

### Prerequisites

- Python 3.10 or higher
- `uv` package manager (install from https://github.com/astral-sh/uv)

### Setup

1. Clone the repository:
```bash
git clone git@github.com:pengguanya/SpendFlow.git
cd SpendFlow
```

2. Install dependencies using `uv`:
```bash
uv sync
```

3. Ensure your data files are in the `data/` directory:
   - `data/sbb_bookings.csv` - SBB train ticket bookings
   - `data/Transaction.pdf` - Reka transaction statement

## Usage

### Running the Dashboard

Start the Streamlit application:

```bash
uv run streamlit run app.py
```

Or use the convenience script:

```bash
./run.sh
```

The dashboard will open in your browser at `http://localhost:8501`.

The dashboard will open in your browser at `http://localhost:8501`.

### Using the Dashboard

1. **Load Data**: Click "Load Data" in the sidebar to load your expense files
2. **Apply Filters**: Use the sidebar filters to narrow down your analysis:
   - Date range
   - Amount thresholds (min/max)
   - Categories
   - Sources
   - Description keywords
3. **Explore Tabs**:
   - **Overview**: Key statistics and time series trends
   - **Distribution**: Histograms and category comparisons
   - **Reconciliation**: Match SBB bookings with Reka transactions
   - **Outliers**: Identify unusual transactions
   - **Raw Data**: View and export filtered data

### Programmatic Usage

You can also use the system programmatically:

```python
from src.core.expense_manager import ExpenseManager

# Initialize manager
manager = ExpenseManager()

# Load data
manager.load_all({
    'sbb': 'data/sbb_bookings.csv',
    'reka': 'data/Transaction.pdf'
})

# Filter data
filtered = manager.filter_data(
    min_amount=30.0,
    categories=['Transport']
)

# Get statistics
stats = manager.get_statistics(filtered)

# Reconcile SBB and Reka
reconciliation = manager.reconcile_sbb_reka(
    amount_tolerance=0.1,
    date_tolerance_days=7
)
```

## Project Structure

```
.
├── src/
│   ├── ingestion/          # Data loaders
│   │   ├── base.py        # Abstract base class
│   │   ├── sbb_loader.py  # SBB CSV loader
│   │   ├── reka_loader.py # Reka PDF loader
│   │   └── factory.py     # Loader factory
│   ├── core/              # Core analysis engine
│   │   ├── models.py      # Data models
│   │   └── expense_manager.py  # Main manager class
│   └── dashboard/         # Streamlit dashboard
│       └── app.py         # Main dashboard app
├── data/                  # Data files (CSV, PDF)
├── tests/                 # Test files
├── app.py                 # Entry point
├── pyproject.toml        # Project configuration
└── README.md             # This file
```

## Extending the System

### Adding a New Data Source

1. Create a new loader class inheriting from `DataLoader`:

```python
from src.ingestion.base import DataLoader

class MyLoader(DataLoader):
    def can_load(self, file_path: str) -> bool:
        return file_path.endswith('.myformat')
    
    def load(self, file_path: str) -> pd.DataFrame:
        # Your loading logic
        # Return DataFrame with columns: date, amount, description, category, source, metadata
        pass
```

2. Register it in the factory:

```python
from src.ingestion.factory import LoaderFactory

factory = LoaderFactory()
factory.register_loader(MyLoader)
```

### Adding New Analysis Features

Extend the `ExpenseManager` class in `src/core/expense_manager.py` with new methods for your analysis needs.

## Data Format

### SBB Bookings CSV

Expected columns:
- `Preis`: Price in CHF (decimal with comma)
- `Reisedatum`: Travel date (DD.MM.YYYY)
- `Strecke`: Route description
- `Tarif`: Ticket type
- Other metadata columns

### Reka Transaction PDF

Expected format:
- Tabular format with Date, Description, Charge, Credit columns
- Date format: DD.MM.YYYY
- Amounts in CHF format

## License

This project is for personal use.

## Contributing

This is a personal project, but suggestions and improvements are welcome!

