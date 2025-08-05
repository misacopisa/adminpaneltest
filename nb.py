import streamlit as st
import requests
import pandas as pd
from datetime import datetime
import json

# Configuration
API_BASE_URL = "https://api8.on10.io"
USER_ID = 4

# Set page config
st.set_page_config(
    page_title="Search Links Admin Panel",
    page_icon="🔍",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .main-header h1 {
        color: white;
        margin: 0;
        text-align: center;
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
    }
    .success-message {
        background: #d4edda;
        color: #155724;
        padding: 0.75rem;
        border-radius: 5px;
        border: 1px solid #c3e6cb;
    }
    .error-message {
        background: #f8d7da;
        color: #721c24;
        padding: 0.75rem;
        border-radius: 5px;
        border: 1px solid #f5c6cb;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="main-header">
    <h1>🔍 Search Links Management Panel</h1>
</div>
""", unsafe_allow_html=True)


# Helper functions
def make_api_request(endpoint, method="GET", data=None):
    """Make API request to the backend"""
    try:
        url = f"{API_BASE_URL}{endpoint}"

        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            response = requests.post(url, json=data)
        elif method == "PUT":
            response = requests.put(url, json=data)
        elif method == "DELETE":
            response = requests.delete(url)

        return response.json() if response.status_code < 400 else None
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None


def load_user_searches():
    """Load all searches for the current user"""
    return make_api_request(f"/search-links/user/{USER_ID}")


def display_metrics():
    """Display summary metrics"""
    data = load_user_searches()
    if data and data.get('success'):
        searches = data.get('data', [])
        total = len(searches)
        active = len([s for s in searches if not s['pause_search']])
        paused = len([s for s in searches if s['pause_search']])

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total Searches", total)
        with col2:
            st.metric("Active Searches", active)
        with col3:
            st.metric("Paused Searches", paused)


# Main navigation
tab1, tab2, tab3, tab4 = st.tabs(["📊 Dashboard", "➕ Add Search", "📝 Manage Searches", "⚙️ Settings"])

with tab1:
    st.header("Dashboard Overview")

    # Display metrics
    display_metrics()

    # Recent searches table
    st.subheader("Recent Searches")
    data = load_user_searches()

    if data and data.get('success'):
        searches = data.get('data', [])
        if searches:
            df = pd.DataFrame(searches)
            df['status'] = df['pause_search'].apply(lambda x: '⏸️ Paused' if x else '▶️ Active')
            df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')

            # Display table with key columns
            display_df = df[['id', 'search_name', 'status', 'created_at']].copy()
            st.dataframe(display_df, use_container_width=True)
        else:
            st.info("No searches found. Add your first search using the 'Add Search' tab.")
    else:
        st.error("Failed to load searches")

with tab2:
    st.header("Add New Search")

    with st.form("add_search_form"):
        col1, col2 = st.columns(2)

        with col1:
            search_name = st.text_input("Search Name*", placeholder="e.g., Tech News Monitor")
            search_link = st.text_input("Search Link*", placeholder="https://example.com/search?q=...")

        with col2:
            telegram_chat_id = st.text_input("Telegram Chat ID (Optional)", placeholder="@username or chat_id")
            pause_search = st.checkbox("Start Paused", value=True)

        submit_button = st.form_submit_button("Add Search", type="primary")

        if submit_button:
            if search_name and search_link:
                new_search = {
                    "user_id": USER_ID,
                    "search_name": search_name,
                    "search_link": search_link,
                    "telegram_chat_id": telegram_chat_id if telegram_chat_id else None,
                    "pause_search": pause_search
                }

                result = make_api_request("/search-links", method="POST", data=new_search)

                if result and result.get('success'):
                    st.success("✅ Search added successfully!")
                    st.rerun()
                else:
                    st.error("❌ Failed to add search. Please check if the name already exists.")
            else:
                st.error("❌ Please fill in all required fields (Search Name and Search Link)")

with tab3:
    st.header("Manage Existing Searches")

    data = load_user_searches()

    if data and data.get('success'):
        searches = data.get('data', [])

        if searches:
            # Filter options
            col1, col2 = st.columns(2)
            with col1:
                status_filter = st.selectbox("Filter by Status", ["All", "Active", "Paused"])
            with col2:
                search_filter = st.text_input("Search by Name", placeholder="Type to filter...")

            # Apply filters
            filtered_searches = searches
            if status_filter == "Active":
                filtered_searches = [s for s in filtered_searches if not s['pause_search']]
            elif status_filter == "Paused":
                filtered_searches = [s for s in filtered_searches if s['pause_search']]

            if search_filter:
                filtered_searches = [s for s in filtered_searches if search_filter.lower() in s['search_name'].lower()]

            # Display searches
            for search in filtered_searches:
                with st.expander(f"{'⏸️' if search['pause_search'] else '▶️'} {search['search_name']}", expanded=False):
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.write(f"**ID:** {search['id']}")
                        st.write(f"**Link:** {search['search_link']}")
                        st.write(f"**Telegram Chat:** {search['telegram_chat_id'] or 'Not set'}")
                        st.write(f"**Created:** {search['created_at']}")
                        st.write(f"**Status:** {'Paused' if search['pause_search'] else 'Active'}")

                    with col2:
                        # Action buttons
                        if search['pause_search']:
                            if st.button("▶️ Resume", key=f"resume_{search['id']}"):
                                result = make_api_request(f"/search-links/{search['id']}/resume", method="PUT")
                                if result and result.get('success'):
                                    st.success("Search resumed!")
                                    st.rerun()
                                else:
                                    st.error("Failed to resume search")
                        else:
                            if st.button("⏸️ Pause", key=f"pause_{search['id']}"):
                                result = make_api_request(f"/search-links/{search['id']}/pause", method="PUT")
                                if result and result.get('success'):
                                    st.success("Search paused!")
                                    st.rerun()
                                else:
                                    st.error("Failed to pause search")

                        # Edit button
                        if st.button("✏️ Edit", key=f"edit_{search['id']}"):
                            st.session_state.editing_search = search

                        # Delete button
                        if st.button("🗑️ Delete", key=f"delete_{search['id']}", type="secondary"):
                            if st.session_state.get(f"confirm_delete_{search['id']}", False):
                                result = make_api_request(f"/search-links/{search['id']}", method="DELETE")
                                if result and result.get('success'):
                                    st.success("Search deleted!")
                                    st.rerun()
                                else:
                                    st.error("Failed to delete search")
                            else:
                                st.session_state[f"confirm_delete_{search['id']}"] = True
                                st.warning("Click delete again to confirm")
        else:
            st.info("No searches found.")

    # Edit modal
    if 'editing_search' in st.session_state:
        search = st.session_state.editing_search

        st.subheader(f"Edit Search: {search['search_name']}")

        with st.form("edit_search_form"):
            col1, col2 = st.columns(2)

            with col1:
                new_name = st.text_input("Search Name", value=search['search_name'])
                new_link = st.text_input("Search Link", value=search['search_link'])

            with col2:
                new_telegram = st.text_input("Telegram Chat ID", value=search['telegram_chat_id'] or "")
                new_pause = st.checkbox("Paused", value=search['pause_search'])

            col1, col2 = st.columns(2)
            with col1:
                if st.form_submit_button("Update Search", type="primary"):
                    update_data = {
                        "search_name": new_name,
                        "search_link": new_link,
                        "telegram_chat_id": new_telegram if new_telegram else None,
                        "pause_search": new_pause
                    }

                    result = make_api_request(f"/search-links/{search['id']}", method="PUT", data=update_data)

                    if result and result.get('success'):
                        st.success("Search updated successfully!")
                        del st.session_state.editing_search
                        st.rerun()
                    else:
                        st.error("Failed to update search")

            with col2:
                if st.form_submit_button("Cancel"):
                    del st.session_state.editing_search
                    st.rerun()

with tab4:
    st.header("Settings & Information")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Configuration")
        st.write(f"**API Base URL:** {API_BASE_URL}")
        st.write(f"**User ID:** {USER_ID}")

        # Test API connection
        if st.button("Test API Connection"):
            health = make_api_request("/health")
            if health and health.get('status') == 'healthy':
                st.success("✅ API connection successful!")
                st.json(health)
            else:
                st.error("❌ API connection failed!")

    with col2:
        st.subheader("Bulk Actions")

        if st.button("📥 Export All Searches", type="secondary"):
            data = load_user_searches()
            if data and data.get('success'):
                searches = data.get('data', [])
                df = pd.DataFrame(searches)
                csv = df.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"searches_user_{USER_ID}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )

        st.markdown("---")

        # Dangerous actions
        st.subheader("⚠️ Danger Zone")
        if st.button("🗑️ Delete All My Searches", type="secondary"):
            if st.session_state.get('confirm_delete_all', False):
                result = make_api_request(f"/search-links/user/{USER_ID}", method="DELETE")
                if result and result.get('success'):
                    st.success("All searches deleted!")
                    st.session_state.confirm_delete_all = False
                    st.rerun()
                else:
                    st.error("Failed to delete searches")
            else:
                st.session_state.confirm_delete_all = True
                st.warning("⚠️ This will delete ALL your searches! Click again to confirm.")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666; padding: 1rem;'>
        Search Links Management Panel | Built with Streamlit
    </div>
    """,
    unsafe_allow_html=True
)