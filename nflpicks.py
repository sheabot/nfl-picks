import argparse
from dataclasses import dataclass

from bs4 import BeautifulSoup
import requests


GAMES = []
TEAMS = {}
REMAP = {
    "JAC": "JAX",
    "WSH": "WAS",
}

@dataclass
class Game:
    away: str
    home: str

    def __str__(self):
        return f"{self.away} vs {self.home}"

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("week")
    args = parser.parse_args()

    return args

def remap_team_name(team):
    if team in REMAP:
        return REMAP[team]
    return team

def add_game(away, home):
    game = Game(remap_team_name(away), remap_team_name(home))
    if game not in GAMES:
        print(f"Added game: {game}")
        GAMES.append(game)

def results_init(away, home):
    away = remap_team_name(away)
    home = remap_team_name(home)
    if away not in TEAMS:
        TEAMS[away] = 0
    if home not in TEAMS:
        TEAMS[home] = 0

def get_cbs_url(week):
    return f"https://www.cbssports.com/nfl/picks/experts/straight-up/{week}/"

def get_espn_url(week):
    return f"https://www.espn.com/nfl/picks/_/seasontype/2/week/{week}"

def get_cbs_picks(week):
    # Get HTML from CBS Sports website
    url = get_cbs_url(week)
    print(f"Getting CBS Sports picks: {url}")
    r = requests.get(url)
    if r.status_code != requests.codes.ok:
        print(f"Bad status code: {r.status_code}")
        return

    # Parse HTML and find table of picks
    soup = BeautifulSoup(r.text, "html.parser")
    tbody = soup.find("div", id="TableBase").find("table").find("tbody")

    # Get all games by away team vs home team
    rows = tbody.find_all("tr")
    for row in rows:
        away_team_row = row.find("div", class_="GameMatchup-team--awayTeam")
        if away_team_row is None:
            # Add row, skip
            continue

        home_team_row = row.find("div", class_="GameMatchup-team--homeTeam")
        away_team_name = away_team_row.find("span", class_="GameMatchup-teamAbbr").text
        home_team_name = home_team_row.find("span", class_="GameMatchup-teamAbbr").text

        add_game(away_team_name, home_team_name)
        results_init(away_team_name, home_team_name)

        cols = row.find_all("td", class_="TableBase-bodyTd--grouped1")
        for col in cols:
            a = col.find("a")
            if a is None:
                continue

            team = remap_team_name(a["href"].split("/")[3])
            TEAMS[team] += 1

        print(f"{away_team_name}: {TEAMS[away_team_name]}")
        print(f"{home_team_name}: {TEAMS[home_team_name]}")

def get_espn_picks(week):
    # Get HTML from ESPN website
    url = get_espn_url(week)
    headers = {
        "Referer": get_espn_url(week),
        "User-Agent": "curl/8.4.0"
    }
    print(f"Getting ESPN picks: {url}")
    r = requests.get(url, headers=headers)
    if r.status_code != requests.codes.ok:
        print(f"Bad status code: {r.status_code}")
        return

    # Parse HTML and get table of games and table of picks
    soup = BeautifulSoup(r.text, "html.parser")
    tables = soup.find_all("table")
    tbody_games = tables[0].find("tbody")
    tbody_picks = tables[1].find("tbody")

    # Get all games by away team vs home team
    rows = tbody_games.find_all("tr")
    for row in rows:
        # Find link in row
        a = row.find("a")
        if a is None:
            continue

        # Get game name from link text
        game = a.text

        # Parse away and home team from link text "Away vs Home"
        away_team_name = game.split()[0]
        home_team_name = game.split()[-1]
        add_game(away_team_name, home_team_name)
        results_init(away_team_name, home_team_name)

    # Get all picks by game
    rows = tbody_picks.find_all("tr")
    for row in rows:
        # Get list of all pick columns
        cols = row.find_all("td")
        for col in cols:
            # Find image in column
            img = col.find("img")
            if img is None:
                continue

            # Parse team name out of image source
            # https://a.espncdn.com/combiner/i?img=/i/teamlogos/nfl/500/tb.png&w=32&h=32
            team = remap_team_name(img["src"].split("/")[-1].split(".")[0].upper())

            # Count pick
            TEAMS[team] += 1

    print("Results:")
    for game in GAMES:
        print(f"{game}")
        away_picks = TEAMS[game.away]
        home_picks = TEAMS[game.home]
        if away_picks > home_picks:
            winner = game.away
            skew = away_picks / (away_picks + home_picks)
        else:
            winner = game.home
            skew = home_picks / (away_picks + home_picks)

        print(f"Picks: {game.away}: {away_picks} vs {game.home}: {home_picks}")
        print(f"Winner: {winner} ({skew*100:.0f}%)")
        print()

def main(week):
    get_cbs_picks(week)
    get_espn_picks(week)

if __name__ == "__main__":
    args = parse_args()
    main(args.week)
