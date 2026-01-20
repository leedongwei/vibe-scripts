# Vibe Scripts

Random scripts, fully vibe coded.

## Table of Contents

- [Setup](#setup)
- [Strava Gear Mileage](#strava-gear-mileage)

## Setup

```bash
python3 -m venv .venv       # Create a virtual environment
source .venv/bin/activate   # Activate the virtual environment

# If there's an error like this
# e.g ModuleNotFoundError: No module named 'requests'
pip install requests        # Replace with missing package name

# MacOS finder: use "cmd + shift + ." to show dot files/folders
mkdir -p .secrets           # Create a secrets folder
```

## Strava Gear Mileage

Query Strava API to break down gear mileage by activity type (e.g. separate "Ride" vs "VirtualRide" distances for a bicycle).

### Setup

1. Create a Strava API app at https://www.strava.com/settings/api
2. Set the callback URL to `http://localhost:8000`
3. Create config file:
   ```bash
   touch .secrets/strava_gear_mileage.json
   ```
4. Then add your credentials in the file:
   ```json
   {"client_id": "YOUR_ID", "client_secret": "YOUR_SECRET"}
   ```
5. Install dependencies
   ```bash
   # Remember to activate the venv (see setup section)
   pip install requests
   ```

### Usage

```bash
python3 strava_gear_mileage.py
```

On first run, your browser will open for Strava authorization. Tokens are saved to the same config file for future runs.

### Output

```
Canyon Endurace (b12042520)
  Ride: 15,042.3 km
  VirtualRide: 3,408.9 km
  GravelRide: 47.2 km
  Total: 18,498.4 km

Nike Pegasus 41 (g24289964)
  Run: 10.9 km
  Total: 10.9 km
```