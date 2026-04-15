import streamlit as st
import pandas as pd
import datetime
from api import get_fixtures, get_tournament_data, get_world_rankings
from database import load_teams, save_team

def render_draft_page():
    st.title("⛳ PGA Fantasy Draft")
    st.write("Select a tournament and draft 5 players for your team!")

    # Fetch the 2026 schedule
    fixtures = get_fixtures("2026", tour_id="2")
    data = None
    
    if fixtures and 'results' in fixtures:
        # Create a dictionary mapping the tournament Name to its ID
        tournaments = {t.get('name', 'Unknown'): t.get('id') for t in fixtures['results']}
        
        options_list = list(tournaments.keys())
        default_idx = 0
        if st.session_state.get('tourney_name') in options_list:
            default_idx = options_list.index(st.session_state.tourney_name)
            
        selected_tournament = st.selectbox("Choose a Tournament:", options=options_list, index=default_idx)
        
        if selected_tournament:
            if st.button(f"📊 View Scoreboard for {selected_tournament}"):
                st.session_state.tourney_id = tournaments[selected_tournament]
                st.session_state.tourney_name = selected_tournament
                st.session_state.page = 'team'
                st.rerun()
                
            with st.spinner(f'Loading field for {selected_tournament}...'):
                data = get_tournament_data(tournament_id=tournaments[selected_tournament])
    else:
        st.info("Could not load the schedule. The API provider may not have published it yet.")

    if data and 'results' in data:
        leaderboard = data['results']['leaderboard']
        
        if not leaderboard:
            st.info("No player data is available for this tournament yet. (Future tournaments might not have a player field listed until closer to the start date).")
        else:
            st.subheader("Draft Your Team")
            
            with st.spinner("Fetching world rankings for tiers..."):
                rankings_data = get_world_rankings()
            
            # Build a dictionary mapping "First Last" -> World Rank
            ranking_dict = {}
            if rankings_data:
                rankings_list = []
                if 'results' in rankings_data and 'rankings' in rankings_data['results']:
                    rankings_list = rankings_data['results']['rankings']
                elif 'rankings' in rankings_data:
                    rankings_list = rankings_data['rankings']
                    
                for p in rankings_list:
                    # Sometimes player details are nested under an inner 'player' key
                    player_info = p.get('player', p) if isinstance(p.get('player'), dict) else p
                    
                    first = str(player_info.get('firstName') or player_info.get('first_name') or '').strip().lower()
                    last = str(player_info.get('lastName') or player_info.get('last_name') or '').strip().lower()
                    full = str(player_info.get('fullName') or player_info.get('player_name') or player_info.get('name') or '').strip().lower()
                    
                    name_key = f"{first} {last}".strip() if first and last else full
                    
                    rank = p.get('rank') or p.get('world_ranking') or p.get('position')
                    if rank is not None:
                        try:
                            ranking_dict[name_key] = int(rank)
                        except (ValueError, TypeError):
                            pass

            if not ranking_dict:
                st.warning("⚠️ Could not map world rankings to players. Displaying alphabetically.")
                with st.expander("🔍 DEBUG: View First Player Data"):
                    st.write("We found the list, but couldn't find the name/rank keys! Check the keys for this player:")
                    st.json(rankings_list[0] if rankings_list else rankings_data)

            # Extract player names from the leaderboard data and match them
            player_data_list = []
            for p in leaderboard:
                first = str(p.get('first_name', '')).strip()
                last = str(p.get('last_name', '')).strip()
                display_name = f"{first} {last}"
                
                name_key = f"{first.lower()} {last.lower()}"
                rank = ranking_dict.get(name_key, 9999)
                player_data_list.append((rank, display_name))
            
            # Sort by rank, then alphabetically by name
            player_data_list.sort(key=lambda x: (x[0], x[1]))
            
            # Extract just the sorted names
            players = [item[1] for item in player_data_list]
            
            # Split players into tiers based on their world rank
            tier1_players = players[:20]
            tier2_players = players[20:60]
            tier3_players = players[60:]

            # Create a two-column layout for a cleaner draft experience
            draft_col, roster_col = st.columns([3, 2], gap="large")
            
            with draft_col:
                st.write("🎯 **Draft Requirements:** 2 from Tier 1 | 2 from Tier 2 | 1 from Tier 3")
                
                team_name = st.text_input("🏷️ Enter your Team Name (required):", value=st.session_state.get('team_name', ''), placeholder="e.g. Tiger's Woodsmen")
                
                # Auto-load existing team selections if they exist in the database or session
                prev_team = []
                if team_name.strip():
                    db_teams = load_teams()
                    for t in db_teams:
                        if t.get('team_name') == team_name.strip() and t.get('tourney_id') == tournaments[selected_tournament]:
                            prev_team = t.get('players', [])
                            break
                
                # Fallback to session state if nothing in DB
                if not prev_team and st.session_state.get('tourney_name') == selected_tournament:
                    prev_team = st.session_state.get('my_team', [])
                    
                default_t1 = [p for p in prev_team if p in tier1_players]
                default_t2 = [p for p in prev_team if p in tier2_players]
                default_t3 = [p for p in prev_team if p in tier3_players]
                
                t1_selections = st.multiselect("🥇 Tier 1 (Top 20) - Select 2:", options=tier1_players, default=default_t1, max_selections=2, placeholder="Select 2 players...")
                t2_selections = st.multiselect("🥈 Tier 2 (Ranks 21-60) - Select 2:", options=tier2_players, default=default_t2, max_selections=2, placeholder="Select 2 players...")
                t3_selections = st.multiselect("🥉 Tier 3 (Ranks 61+) - Select 1:", options=tier3_players, default=default_t3, max_selections=1, placeholder="Select 1 player...")
                
                selected_players = t1_selections + t2_selections + t3_selections
                
                # Visual progress bar for the draft
                st.progress(len(selected_players) / 5.0, text=f"Draft Progress: {len(selected_players)}/5 slots filled")
                
                # Validate correct tier distribution
                is_valid_draft = len(t1_selections) == 2 and len(t2_selections) == 2 and len(t3_selections) == 1 and len(team_name.strip()) > 0
                
                if is_valid_draft:
                    st.success("Roster complete! Ready to save.")
                    if st.button("💾 Save Team & View Scoreboard", type="primary", use_container_width=True):
                        save_team(team_name.strip(), selected_players, tournaments[selected_tournament], selected_tournament)
                        st.session_state.my_team = selected_players
                        st.session_state.team_name = team_name.strip()
                        st.session_state.tourney_id = tournaments[selected_tournament]
                        st.session_state.tourney_name = selected_tournament
                        st.session_state.page = 'team'
                        st.rerun() # Immediately switch views
                else:
                    missing = []
                    if len(team_name.strip()) == 0: missing.append("Team Name")
                    if len(t1_selections) < 2: missing.append(f"{2 - len(t1_selections)} from Tier 1")
                    if len(t2_selections) < 2: missing.append(f"{2 - len(t2_selections)} from Tier 2")
                    if len(t3_selections) < 1: missing.append(f"{1 - len(t3_selections)} from Tier 3")
                    if missing:
                        st.info(f"Still need: {', '.join(missing)}")

            with roster_col:
                st.markdown("### 📋 Your Roster")
                for i in range(5):
                    if i < len(selected_players):
                        # Determine tier for display dynamically
                        tier_emoji = "🥇" if selected_players[i] in t1_selections else ("🥈" if selected_players[i] in t2_selections else "🥉")
                        st.info(f"{tier_emoji} **{selected_players[i]}**")
                    else:
                        st.button(f"Slot {i+1} (Empty)", disabled=True, key=f"empty_{i}", use_container_width=True)

def render_scoreboard_page():
    st.title("🏆 Tournament Scoreboard")
    st.subheader(f"Tournament: {st.session_state.tourney_name}")
    
    if st.button("✏️ Edit Team / New Draft"):
        st.session_state.page = 'home'
        st.rerun()
        
    with st.spinner("Fetching live tournament scores..."):
        data = get_tournament_data(tournament_id=st.session_state.tourney_id)
        
    if data and 'results' in data:
        leaderboard = data['results']['leaderboard']
        
        if not leaderboard:
            st.info("No live scores available yet for this tournament.")
        else:
            # 1. Pre-calculate all player scores so we don't loop endlessly
            player_scores = {}
            for player in leaderboard:
                name = f"{player.get('first_name')} {player.get('last_name')}"
                score_str = player.get('total_to_par', '0')
                
                numeric_score = 0
                if score_str == "E":
                    numeric_score = 0
                elif isinstance(score_str, (int, float)):
                    numeric_score = int(score_str)
                elif isinstance(score_str, str) and score_str.lstrip('+-').isdigit():
                    numeric_score = int(score_str)
                    
                player_scores[name] = {
                    "score_str": score_str,
                    "numeric": numeric_score,
                    "position": player.get('position', '-'),
                    "thru": player.get('thru', '-')
                }
            
            # 2. Load all drafted teams for this tournament
            all_teams = load_teams()
            tourney_teams = [t for t in all_teams if t['tourney_id'] == st.session_state.tourney_id]
            
            if not tourney_teams:
                st.warning("No teams have been drafted for this tournament yet.")
            else:
                team_leaderboard = []
                
                for t in tourney_teams:
                    team_total = 0
                    t_players = []
                    
                    for p_name in t['players']:
                        if p_name in player_scores:
                            team_total += player_scores[p_name]['numeric']
                            t_players.append({
                                "Player": p_name,
                                "Score": player_scores[p_name]['score_str'],
                                "Position": player_scores[p_name]['position'],
                                "Thru": player_scores[p_name]['thru']
                            })
                        else:
                            t_players.append({
                                "Player": p_name,
                                "Score": "N/A",
                                "Position": "-",
                                "Thru": "-"
                            })
                    
                    team_leaderboard.append({
                        "Team Name": t['team_name'],
                        "Total Score": team_total,
                        "Players": t_players,
                        "Is Current User": t.get('team_name') == st.session_state.get('team_name')
                    })
                
                # 3. Sort by lowest score (golf rules)
                team_leaderboard.sort(key=lambda x: x["Total Score"])
                
                # 4. Display global standings
                st.markdown("### 🥇 Current Standings")
                for rank, t in enumerate(team_leaderboard, 1):
                    # Add a star emoji to the user's own team so it's easy to spot
                    icon = "⭐" if t["Is Current User"] else "⛳"
                    
                    with st.expander(f"**{rank}. {icon} {t['Team Name']}** | Total: {t['Total Score']}"):
                        df = pd.DataFrame(t['Players'])
                        st.table(df)