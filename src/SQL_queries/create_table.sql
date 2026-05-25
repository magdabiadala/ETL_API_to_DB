CREATE TABLE IF NOT EXISTS users (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    api_id INTEGER NOT NULL,
    firstName TEXT NOT NULL,
    lastName TEXT NOT NULL,
    birthDate TEXT NOT NULL,
    eyeColor TEXT,
    hair_color TEXT,
    hair_type TEXT,    
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    country TEXT,
    favourite_category TEXT NOT NULL
    )