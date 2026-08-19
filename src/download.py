"""Telecharge la transmission Klaxo-3 (releves NUFORC) si elle n'est pas deja presente."""
import os
import urllib.request

URL = "https://raw.githubusercontent.com/planetsig/ufo-reports/master/csv-data/ufo-complete-geocoded-time-standardized.csv"
DEST = os.path.join(os.path.dirname(__file__), "..", "data", "releves_klaxo3.csv")

COLUMNS = [
    "datetime", "city", "state", "country", "shape",
    "duration_seconds", "duration_hours_min", "comments",
    "date_posted", "latitude", "longitude",
]


def ensure_data():
    dest = os.path.abspath(DEST)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.exists(dest):
        print(f"Telechargement de la transmission vers {dest} ...")
        urllib.request.urlretrieve(URL, dest)
        print("Telechargement termine.")
    else:
        print(f"Transmission deja presente : {dest}")
    return dest


if __name__ == "__main__":
    ensure_data()
