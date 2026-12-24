import random

machine_registry = {
    "Fish Net": {
        "type": "Machine",
        "production": {"Raw Fish": lambda: random.randint(1, 3)},
        "roundly": True,
    },
    "Quarry": {
        "type": "Machine",
        "production": {"Stone": lambda: random.randint(1, 3)},
        "roundly": True,
    },
    "Clay Pit": {
        "type": "Machine",
        "production": {"Clay": lambda: random.randint(1, 2)},
        "roundly": True,
    },
    "Scrap Magnet": {
        "type": "Machine",
        "production": {"Metal Scraps": lambda: random.randint(0, 2)},
        "roundly": True,
    },
}