import json
import os

TEAMS_FILE = "teams_data.json"

def load_teams():
    if os.path.exists(TEAMS_FILE):
        with open(TEAMS_FILE, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def save_team(team_name, players, tourney_id, tourney_name):
    teams = load_teams()
    # Update team if it already exists for this tournament, otherwise append
    for t in teams:
        if t['team_name'] == team_name and t['tourney_id'] == tourney_id:
            t['players'] = players
            break
    else:
        teams.append({
            "team_name": team_name,
            "players": players,
            "tourney_id": tourney_id,
            "tourney_name": tourney_name
        })
    with open(TEAMS_FILE, "w") as f:
        json.dump(teams, f, indent=4)