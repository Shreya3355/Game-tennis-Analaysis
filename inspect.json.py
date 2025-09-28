import requests
import json

API_KEY = "anAKj22w1b3c7O5qjxsABhs7vtk2FfJus81UCezW"

def fetch_competitions():
    url = f"https://api.sportradar.com/tennis/trial/v3/en/competitions.json?api_key={API_KEY}"
    response = requests.get(url)
    data = response.json()

    # Save raw JSON for inspection
    with open("competitions.json", "w") as f:
        json.dump(data, f, indent=4)

    return data

def fetch_complexes():
    url = f"https://api.sportradar.com/tennis/trial/v3/en/complexes.json?api_key={API_KEY}"
    response = requests.get(url)
    data = response.json()

    with open("complexes.json", "w") as f:
        json.dump(data, f, indent=4)

    return data

def fetch_doubles_rankings():
    url = f"https://api.sportradar.com/tennis/trial/v3/en/doubles/rankings.json?api_key={API_KEY}"
    response = requests.get(url)
    data = response.json()

    with open("doubles_rankings.json", "w") as f:
        json.dump(data, f, indent=4)

    return data
