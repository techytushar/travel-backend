import pandas as pd
import json
import pycountry

def get_iso2(country_name):
    try:
        country = pycountry.countries.lookup(country_name)
        return country.alpha_2
    except:
        return None

# ==============================
# CONFIGURATION
# ==============================

INPUT_CSV = "simplemaps_worldcities_basicv1.901\worldcities.csv"      # Your SimpleMaps CSV
OUTPUT_JSON = "cities.min.json"

MIN_POPULATION = 2000              # Remove tiny towns (adjust if needed)
REMOVE_DUPLICATES = True           # Remove duplicate city+country combos

# ==============================
# LOAD CSV
# ==============================

print("Loading CSV...")
df = pd.read_csv(INPUT_CSV)

# ==============================
# CLEAN & FILTER
# ==============================

print("Cleaning data...")

# Keep only required columns
required_columns = [
    "city",
    "lat",
    "lng",
    "country",
    "iso2",
    "population"
]

df = df[required_columns]

# Drop rows with missing critical data
df = df.dropna(subset=["city", "lat", "lng", "country"])

# Fill missing population with 0
df["population"] = df["population"].fillna(0)

# Convert population to int
df["population"] = df["population"].astype(int)

# Remove very small towns
df = df[df["population"] >= MIN_POPULATION]

# Remove duplicates (city + country)
if REMOVE_DUPLICATES:
    df = df.drop_duplicates(subset=["city", "country"])


# Sort by population DESC
df = df.sort_values(by="population", ascending=False)

# ==============================
# GENERATE FINAL STRUCTURE
# ==============================

print("Generating optimized structure...")

cities = []

for idx, row in enumerate(df.itertuples(), start=1):
    if pd.isna(row.iso2):
        iso2 = get_iso2(row.country)
    else:
        iso2 = row.iso2.strip()

    city_obj = {
        "id": idx,
        "name": row.city.strip(),
        "name_lc": row.city.strip().lower(),
        "country": row.country.strip(),
        "country_code": iso2,
        "population": int(row.population),
        "lat": round(float(row.lat), 6),
        "lng": round(float(row.lng), 6)
    }
    cities.append(city_obj)

# ==============================
# WRITE MINIFIED JSON
# ==============================

print(f"Writing {len(cities)} cities to JSON...")

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(cities, f, ensure_ascii=False, separators=(",", ":"))

print("✅ Done! File generated:", OUTPUT_JSON)
print("Final city count:", len(cities))