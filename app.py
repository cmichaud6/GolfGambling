import streamlit as st

from views import render_draft_page, render_scoreboard_page

def main():
    st.set_page_config(page_title="PGA Fantasy Tracker", page_icon="⛳")
    
    # Initialize session state for multi-page navigation and team storage
    if 'page' not in st.session_state:
        st.session_state.page = 'home'
    if 'my_team' not in st.session_state:
        st.session_state.my_team = []
    if 'tourney_id' not in st.session_state:
        st.session_state.tourney_id = None
    if 'tourney_name' not in st.session_state:
        st.session_state.tourney_name = None
    if 'team_name' not in st.session_state:
        st.session_state.team_name = ""

    if "RAPIDAPI_KEY" not in st.secrets or not st.secrets["RAPIDAPI_KEY"]:
        st.warning("Please add your RapidAPI Key to your Streamlit secrets (`.streamlit/secrets.toml`) to fetch live data.")
        return

    # --- PAGE ROUTING ---
    if st.session_state.page == 'home':
        render_draft_page()
    elif st.session_state.page == 'team':
        render_scoreboard_page()

if __name__ == "__main__":
    main()