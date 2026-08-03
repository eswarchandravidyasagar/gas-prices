"""Fallback KWCG stations when Overpass is unavailable (demo / offline)."""

# Approximate real-world locations around KWCG for local demos
FALLBACK_STATIONS = [
    {"osm_id": 900001, "name": "Costco Gasoline", "brand": "Costco", "city": "Kitchener", "address": "4438 King St E", "lat": 43.4015, "lon": -80.3910},
    {"osm_id": 900002, "name": "Petro-Canada", "brand": "Petro-Canada", "city": "Waterloo", "address": "550 King St N", "lat": 43.4975, "lon": -80.5260},
    {"osm_id": 900003, "name": "Shell", "brand": "Shell", "city": "Waterloo", "address": "415 Erb St W", "lat": 43.4610, "lon": -80.5505},
    {"osm_id": 900004, "name": "Esso", "brand": "Esso", "city": "Kitchener", "address": "851 Victoria St N", "lat": 43.4688, "lon": -80.4862},
    {"osm_id": 900005, "name": "Canadian Tire Gas+", "brand": "Canadian Tire", "city": "Kitchener", "address": "1005 Ottawa St N", "lat": 43.4455, "lon": -80.4570},
    {"osm_id": 900006, "name": "Pioneer", "brand": "Pioneer", "city": "Cambridge", "address": "200 Hespeler Rd", "lat": 43.3930, "lon": -80.3235},
    {"osm_id": 900007, "name": "Circle K", "brand": "Circle K", "city": "Cambridge", "address": "750 Coronation Blvd", "lat": 43.3785, "lon": -80.3150},
    {"osm_id": 900008, "name": "Husky", "brand": "Husky", "city": "Guelph", "address": "490 Woodlawn Rd W", "lat": 43.5580, "lon": -80.2905},
    {"osm_id": 900009, "name": "Shell", "brand": "Shell", "city": "Guelph", "address": "20 Wellington St W", "lat": 43.5425, "lon": -80.2500},
    {"osm_id": 900010, "name": "Esso", "brand": "Esso", "city": "Guelph", "address": "355 Stone Rd W", "lat": 43.5185, "lon": -80.2360},
    {"osm_id": 900011, "name": "Petro-Canada", "brand": "Petro-Canada", "city": "Kitchener", "address": "1170 Courtland Ave E", "lat": 43.4280, "lon": -80.4375},
    {"osm_id": 900012, "name": "Ultramar", "brand": "Ultramar", "city": "Waterloo", "address": "255 Weber St N", "lat": 43.4820, "lon": -80.5200},
    {"osm_id": 900013, "name": "Mobil", "brand": "Mobil", "city": "Cambridge", "address": "1150 Franklin Blvd", "lat": 43.3650, "lon": -80.3055},
    {"osm_id": 900014, "name": "Esso", "brand": "Esso", "city": "Waterloo", "address": "75 University Ave W", "lat": 43.4728, "lon": -80.5440},
    {"osm_id": 900015, "name": "Shell", "brand": "Shell", "city": "Kitchener", "address": "1400 Ottawa St S", "lat": 43.4125, "lon": -80.4650},
]