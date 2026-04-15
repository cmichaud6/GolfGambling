import streamlit as st
import requests

API_HOST = "golf-leaderboard-data.p.rapidapi.com"

def get_tournament_data(tournament_id):
    # Updated to a more standard endpoint format. 
    url = f"https://{API_HOST}/leaderboard/{tournament_id}"
    headers = {
        "X-RapidAPI-Key": st.secrets["RAPIDAPI_KEY"],
        "X-RapidAPI-Host": API_HOST
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return None

@st.cache_data(ttl=86400) # Cache for 24 hours to save API calls
def get_fixtures(year, tour_id="2"):
    url = f"https://{API_HOST}/fixtures/{tour_id}/{year}"
    headers = {
        "X-RapidAPI-Key": st.secrets["RAPIDAPI_KEY"],
        "X-RapidAPI-Host": API_HOST
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching schedule: {e}")
        return None

@st.cache_data(ttl=86400) # Cache for 24 hours to save API calls
def get_world_rankings(cache_buster=2): 
    url = f"https://{API_HOST}/world-rankings" 
    headers = {
        "X-RapidAPI-Key": st.secrets["RAPIDAPI_KEY"],
        "X-RapidAPI-Host": API_HOST
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching world rankings: {e}")
        return None