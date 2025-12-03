"""Main Streamlit dashboard application."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from pathlib import Path
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.expense_manager import ExpenseManager


def init_session_state():
    """Initialize session state variables."""
    if 'expense_manager' not in st.session_state:
        st.session_state.expense_manager = None
    if 'data_loaded' not in st.session_state:
        st.session_state.data_loaded = False


def load_data():
    """Load data from files."""
    data_dir = Path('data')
    
    file_paths = {}
    if (data_dir / 'sbb_bookings.csv').exists():
        file_paths['sbb'] = str(data_dir / 'sbb_bookings.csv')
    if (data_dir / 'Transaction.pdf').exists():
        file_paths['reka'] = str(data_dir / 'Transaction.pdf')
    
    if not file_paths:
        st.error("No data files found in data/ directory")
        return False
    
    try:
        manager = ExpenseManager()
        manager.load_all(file_paths)
        st.session_state.expense_manager = manager
        st.session_state.data_loaded = True
        return True
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return False


def main():
    """Main application entry point."""
    st.set_page_config(
        page_title="SpendFlow - Expense Analysis",
        page_icon="💰",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    init_session_state()
    
    # Sidebar
    st.sidebar.title("SpendFlow")
    st.sidebar.markdown("### Configuration")
    
    # Load data button
    if st.sidebar.button("Load Data", type="primary"):
        with st.spinner("Loading data..."):
            if load_data():
                st.sidebar.success("Data loaded successfully!")
                st.rerun()
    
    if not st.session_state.data_loaded:
        st.title("Welcome to SpendFlow")
        st.info("Click 'Load Data' in the sidebar to begin analysis.")
        return
    
    manager = st.session_state.expense_manager
    
    # Filters
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Filters")
    
    # Date range
    all_dates = manager.transactions['date'].dropna()
    if not all_dates.empty:
        min_date = all_dates.min().date()
        max_date = all_dates.max().date()
        
        date_range = st.sidebar.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )
        
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date = datetime.combine(date_range[0], datetime.min.time())
            end_date = datetime.combine(date_range[1], datetime.max.time())
        else:
            start_date = datetime.combine(min_date, datetime.min.time())
            end_date = datetime.combine(max_date, datetime.max.time())
    else:
        start_date = None
        end_date = None
    
    # Amount filters
    min_amount = st.sidebar.number_input(
        "Min Amount (CHF)",
        min_value=0.0,
        value=0.0,
        step=1.0
    )
    
    max_amount = st.sidebar.number_input(
        "Max Amount (CHF)",
        min_value=0.0,
        value=float('inf') if manager.transactions.empty else manager.transactions['amount'].abs().max(),
        step=1.0
    )
    
    if max_amount == 0:
        max_amount = None
    
    # Category filter
    categories = manager.transactions['category'].unique().tolist()
    selected_categories = st.sidebar.multiselect(
        "Categories",
        options=categories,
        default=categories
    )
    
    # Source filter
    sources = manager.transactions['source'].unique().tolist()
    selected_sources = st.sidebar.multiselect(
        "Sources",
        options=sources,
        default=sources
    )
    
    # Description filter
    description_filter = st.sidebar.text_input(
        "Description Contains",
        value=""
    )
    
    # Apply filters
    filtered_df = manager.filter_data(
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount if min_amount > 0 else None,
        max_amount=max_amount if max_amount and max_amount < float('inf') else None,
        categories=selected_categories if selected_categories else None,
        sources=selected_sources if selected_sources else None,
        description_contains=description_filter if description_filter else None,
    )
    
    # Main content
    st.title("💰 SpendFlow - Expense Analysis Dashboard")
    
    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Overview",
        "Distribution",
        "Reconciliation",
        "Outliers",
        "Raw Data"
    ])
    
    with tab1:
        show_overview(manager, filtered_df)
    
    with tab2:
        show_distribution(manager, filtered_df)
    
    with tab3:
        show_reconciliation(manager)
    
    with tab4:
        show_outliers(manager, filtered_df)
    
    with tab5:
        show_raw_data(filtered_df)


def show_overview(manager: ExpenseManager, df: pd.DataFrame):
    """Show overview statistics and trends."""
    st.header("Overview Statistics")
    
    stats = manager.get_statistics(df)
    
    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Transactions", stats['total_count'])
    
    with col2:
        st.metric("Total Expenses", f"{stats['total_expenses']:.2f} CHF")
    
    with col3:
        st.metric("Total Income", f"{stats['total_income']:.2f} CHF")
    
    with col4:
        net = stats['total_income'] - stats['total_expenses']
        st.metric("Net", f"{net:.2f} CHF", delta=f"{net:.2f} CHF")
    
    st.markdown("---")
    
    # Time series
    st.subheader("Time Series Analysis")
    
    period = st.selectbox(
        "Period",
        options=['day', 'week', 'month', 'quarter', 'year'],
        index=2
    )
    
    time_series = manager.get_time_series(period=period, df=df)
    
    if not time_series.empty:
        fig = px.line(
            time_series,
            x='period',
            y='total_amount',
            title=f'Total Amount by {period.capitalize()}',
            markers=True
        )
        fig.update_layout(xaxis_title='Period', yaxis_title='Amount (CHF)')
        st.plotly_chart(fig, use_container_width=True)
        
        # Bar chart for counts
        fig2 = px.bar(
            time_series,
            x='period',
            y='count',
            title=f'Transaction Count by {period.capitalize()}'
        )
        fig2.update_layout(xaxis_title='Period', yaxis_title='Count')
        st.plotly_chart(fig2, use_container_width=True)
    
    # Category breakdown
    st.subheader("Category Breakdown")
    category_breakdown = manager.get_category_breakdown(df)
    
    if not category_breakdown.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.pie(
                category_breakdown,
                values='total_amount',
                names='category',
                title='Total Amount by Category'
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = px.bar(
                category_breakdown,
                x='category',
                y='total_amount',
                title='Total Amount by Category'
            )
            fig.update_layout(xaxis_title='Category', yaxis_title='Amount (CHF)')
            st.plotly_chart(fig, use_container_width=True)


def show_distribution(manager: ExpenseManager, df: pd.DataFrame):
    """Show distribution analysis."""
    st.header("Distribution Analysis")
    
    if df.empty:
        st.info("No data to display. Adjust filters to see data.")
        return
    
    # Amount distribution histogram
    st.subheader("Amount Distribution")
    
    expenses = df[df['amount'] < 0]['amount'].abs()
    
    if not expenses.empty:
        fig = px.histogram(
            x=expenses,
            nbins=30,
            title='Distribution of Expense Amounts',
            labels={'x': 'Amount (CHF)', 'y': 'Frequency'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Category comparison
    st.subheader("Category Comparison")
    category_breakdown = manager.get_category_breakdown(df)
    
    if not category_breakdown.empty:
        fig = px.bar(
            category_breakdown,
            x='category',
            y=['total_amount', 'average_amount'],
            title='Category Statistics',
            barmode='group'
        )
        fig.update_layout(xaxis_title='Category', yaxis_title='Amount (CHF)')
        st.plotly_chart(fig, use_container_width=True)
        
        st.dataframe(category_breakdown, use_container_width=True)


def show_reconciliation(manager: ExpenseManager):
    """Show reconciliation between SBB and Reka."""
    st.header("SBB vs Reka Reconciliation")
    
    if manager.sbb_bookings.empty or manager.reka_transactions.empty:
        st.warning("Both SBB and Reka data are required for reconciliation.")
        return
    
    # Reconciliation parameters
    col1, col2 = st.columns(2)
    
    with col1:
        amount_tolerance = st.number_input(
            "Amount Tolerance (CHF)",
            min_value=0.0,
            value=0.1,
            step=0.1
        )
    
    with col2:
        date_tolerance = st.number_input(
            "Date Tolerance (days)",
            min_value=0,
            value=7,
            step=1
        )
    
    if st.button("Run Reconciliation"):
        with st.spinner("Reconciling data..."):
            reconciliation_df = manager.reconcile_sbb_reka(
                amount_tolerance=amount_tolerance,
                date_tolerance_days=date_tolerance
            )
            
            if reconciliation_df.empty:
                st.info("No reconciliation results.")
                return
            
            # Summary
            matched = len(reconciliation_df[reconciliation_df['status'] == 'Matched'])
            unmatched = len(reconciliation_df[reconciliation_df['status'] == 'Unmatched'])
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Records", len(reconciliation_df))
            with col2:
                st.metric("Matched", matched)
            with col3:
                st.metric("Unmatched", unmatched)
            
            # Display results
            st.subheader("Reconciliation Results")
            st.dataframe(reconciliation_df, use_container_width=True)
            
            # Download button
            csv = reconciliation_df.to_csv(index=False)
            st.download_button(
                label="Download Reconciliation CSV",
                data=csv,
                file_name=f"reconciliation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )


def show_outliers(manager: ExpenseManager, df: pd.DataFrame):
    """Show outlier analysis."""
    st.header("Outlier Analysis")
    
    method = st.selectbox(
        "Detection Method",
        options=['iqr', 'zscore'],
        index=0
    )
    
    outliers = manager.find_outliers(df=df, method=method)
    
    if outliers.empty:
        st.info("No outliers detected.")
        return
    
    st.metric("Outliers Found", len(outliers))
    
    # Outlier visualization
    if not df.empty:
        amounts = df['amount'].abs()
        
        fig = go.Figure()
        
        # All data
        fig.add_trace(go.Scatter(
            x=range(len(df)),
            y=amounts,
            mode='markers',
            name='All Transactions',
            marker=dict(color='blue', size=5, opacity=0.5)
        ))
        
        # Outliers
        outlier_indices = outliers.index.tolist()
        outlier_amounts = outliers['amount'].abs()
        
        fig.add_trace(go.Scatter(
            x=outlier_indices,
            y=outlier_amounts,
            mode='markers',
            name='Outliers',
            marker=dict(color='red', size=10)
        ))
        
        fig.update_layout(
            title='Outlier Detection',
            xaxis_title='Transaction Index',
            yaxis_title='Amount (CHF)'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Outlier table
    st.subheader("Outlier Transactions")
    st.dataframe(outliers, use_container_width=True)


def show_raw_data(df: pd.DataFrame):
    """Show raw data table."""
    st.header("Raw Data")
    
    if df.empty:
        st.info("No data to display. Adjust filters to see data.")
        return
    
    st.dataframe(df, use_container_width=True)
    
    # Download buttons
    col1, col2 = st.columns(2)
    
    with col1:
        csv = df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"expenses_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    with col2:
        # Excel export
        from io import BytesIO
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Expenses')
        excel_data = output.getvalue()
        
        st.download_button(
            label="Download Excel",
            data=excel_data,
            file_name=f"expenses_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )


if __name__ == "__main__":
    main()

