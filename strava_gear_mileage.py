#!/usr/bin/env python3
"""
Strava Gear Mileage - Break down gear mileage by activity type.

Setup:
1. Create Strava API app at https://www.strava.com/settings/api
2. Set callback URL to http://localhost:8000
3. Create .secrets/strava_gear_mileage.json with {"client_id": "...", "client_secret": "..."}

Usage: python3 strava_gear_mileage.py
"""

import http.server
import json
import threading
import time
import urllib.parse
import webbrowser
from collections import defaultdict
from pathlib import Path

import requests

CONFIG_FILE = Path(__file__).parent / ".secrets" / "strava_gear_mileage.json"
STRAVA_API = "https://www.strava.com"
REDIRECT_PORT = 8000


def load_config():
    if not CONFIG_FILE.exists():
        print(f"Error: Missing {CONFIG_FILE}")
        print('Create it with: {"client_id": "...", "client_secret": "..."}')
        raise SystemExit(1)
    return json.load(open(CONFIG_FILE))


def save_config(config):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    json.dump(config, open(CONFIG_FILE, "w"), indent=2)


def refresh_access_token(config):
    response = requests.post(f"{STRAVA_API}/oauth/token", data={
        "client_id": config["client_id"],
        "client_secret": config["client_secret"],
        "grant_type": "refresh_token",
        "refresh_token": config["refresh_token"],
    })
    response.raise_for_status()
    config.update(response.json())
    save_config(config)
    return config


def exchange_code_for_tokens(config, code):
    response = requests.post(f"{STRAVA_API}/oauth/token", data={
        "client_id": config["client_id"],
        "client_secret": config["client_secret"],
        "code": code,
        "grant_type": "authorization_code",
    })
    response.raise_for_status()
    config.update(response.json())
    save_config(config)
    return config


class OAuthHandler(http.server.BaseHTTPRequestHandler):
    auth_code = None

    def do_GET(self):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        OAuthHandler.auth_code = params.get("code", [None])[0]

        self.send_response(200 if OAuthHandler.auth_code else 400)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        if OAuthHandler.auth_code:
            self.wfile.write(b"<h1>Success!</h1><p>You can close this window.</p>")
        else:
            self.wfile.write(b"<h1>Error</h1>")

    def log_message(self, *args):
        pass


def run_oauth_flow(config):
    server = http.server.HTTPServer(("localhost", REDIRECT_PORT), OAuthHandler)
    threading.Thread(target=server.handle_request).start()

    auth_url = f"{STRAVA_API}/oauth/authorize?" + urllib.parse.urlencode({
        "client_id": config["client_id"],
        "redirect_uri": f"http://localhost:{REDIRECT_PORT}",
        "response_type": "code",
        "scope": "activity:read_all",
    })

    print("Opening browser for Strava authorization...")
    webbrowser.open(auth_url)

    server.shutdown()

    if not OAuthHandler.auth_code:
        print("Error: Authorization failed.")
        raise SystemExit(1)

    print("Authorization successful!")
    return exchange_code_for_tokens(config, OAuthHandler.auth_code)


def get_access_token(config):
    if "access_token" not in config:
        config = run_oauth_flow(config)
    elif config.get("expires_at", 0) < time.time():
        print("Token expired, refreshing...")
        config = refresh_access_token(config)
    return config["access_token"]


def fetch_activities(token):
    activities = []
    page = 1
    headers = {"Authorization": f"Bearer {token}"}

    while True:
        print(f"Fetching activities page {page}...")
        response = requests.get(
            f"{STRAVA_API}/api/v3/athlete/activities",
            headers=headers,
            params={"page": page, "per_page": 200},
        )
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        activities.extend(batch)
        page += 1

    print(f"Fetched {len(activities)} activities")
    return activities


def fetch_gear_name(token, gear_id):
    response = requests.get(
        f"{STRAVA_API}/api/v3/gear/{gear_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    return response.json().get("name", gear_id) if response.ok else gear_id


def calculate_mileage(activities):
    mileage = defaultdict(lambda: defaultdict(float))

    for activity in activities:
        gear_id = activity.get("gear_id")
        if gear_id:
            sport = activity.get("sport_type") or activity.get("type") or "Unknown"
            mileage[gear_id][sport] += activity.get("distance", 0)

    return {
        gear: {sport: m / 1000 for sport, m in sports.items()}
        for gear, sports in mileage.items()
    }


def main():
    print("\n===== Strava Gear Mileage =====")
    exit
    config = load_config()
    token = get_access_token(config)
    activities = fetch_activities(token)
    mileage = calculate_mileage(activities)

    if not mileage:
        print("\nNo activities with gear found")
        return

    totals = {gear: sum(sports.values()) for gear, sports in mileage.items()}
    sorted_gears = sorted(totals, key=totals.get, reverse=True)

    print("\nFetching gear names...")
    names = {gear: fetch_gear_name(token, gear) for gear in sorted_gears}

    for gear in sorted_gears:
        print(f"\n{names[gear]} ({gear})")
        for sport, km in sorted(mileage[gear].items(), key=lambda x: -x[1]):
            print(f"  {sport}: {km:,.1f} km")
        print(f"  Total: {totals[gear]:,.1f} km")


if __name__ == "__main__":
    main()
