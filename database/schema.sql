-- FeastForward Database Schema

DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS pickup_requests;
DROP TABLE IF EXISTS scrap_listings;
DROP TABLE IF EXISTS waste_records;
DROP TABLE IF EXISTS food_listings;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('provider','ngo','farmer','collector','admin')),
    org_name TEXT,
    phone TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE food_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id INTEGER NOT NULL,
    food_name TEXT NOT NULL,
    quantity_kg REAL NOT NULL,
    food_type TEXT,
    prepared_time TEXT,
    expiry_time TEXT,
    pickup_location TEXT,
    contact TEXT,
    status TEXT DEFAULT 'Available' CHECK(status IN ('Available','Claimed','Picked Up','Expired')),
    claimed_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(provider_id) REFERENCES users(id),
    FOREIGN KEY(claimed_by) REFERENCES users(id)
);

CREATE TABLE waste_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id INTEGER NOT NULL,
    waste_date TEXT NOT NULL,
    quantity_kg REAL NOT NULL,
    category TEXT DEFAULT 'General',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(provider_id) REFERENCES users(id)
);

CREATE TABLE scrap_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id INTEGER NOT NULL,
    scrap_type TEXT NOT NULL,
    quantity_kg REAL NOT NULL,
    source TEXT,
    available_date TEXT,
    suitable_for TEXT,
    status TEXT DEFAULT 'Available' CHECK(status IN ('Available','Claimed','Picked Up')),
    claimed_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(provider_id) REFERENCES users(id),
    FOREIGN KEY(claimed_by) REFERENCES users(id)
);

CREATE TABLE pickup_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_id INTEGER NOT NULL,
    waste_type TEXT NOT NULL,
    quantity_kg REAL NOT NULL,
    pickup_location TEXT,
    pickup_date TEXT,
    pickup_time TEXT,
    collection_partner_id INTEGER,
    status TEXT DEFAULT 'Requested' CHECK(status IN ('Requested','Accepted','Scheduled','Collected','Completed')),
    destination TEXT DEFAULT 'Biogas Facility',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(provider_id) REFERENCES users(id),
    FOREIGN KEY(collection_partner_id) REFERENCES users(id)
);

CREATE TABLE notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    is_read INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
