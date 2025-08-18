CREATE TABLE  extract_list (
    id UUID PRIMARY KEY, 
    sku TEXT UNIQUE NOT NULL,
    skus TEXT[], 
    name TEXT NOT NULL, 
    url TEXT NOT NULL, 
    preview_url TEXT, 
    price NUMERIC, 
    market TEXT, -- FRA, USA, GBR, etc.
    currency TEXT, -- EUR, USD, GBP, etc.
    source TEXT, -- HERMES, CARTIER, etc.
    extras JSONB,
    extracted BOOLEAN DEFAULT FALSE,
    in_progress BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
)
;

CREATE TABLE  historical_extract_list (
    id UUID PRIMARY KEY, 
    sku TEXT UNIQUE NOT NULL,
    skus TEXT[], 
    name TEXT NOT NULL, 
    url TEXT NOT NULL, 
    preview_url TEXT, 
    price NUMERIC, 
    market TEXT, 
    currency TEXT, 
    source TEXT, 
    extracted BOOLEAN DEFAULT FALSE,
    extras JSONB,
    year INT,
    month INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
)
;
