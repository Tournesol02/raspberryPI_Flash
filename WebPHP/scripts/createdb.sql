CREATE TABLE IF NOT EXISTS users(username TEXT, passwrd TEXT, id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE IF NOT EXISTS patients(pname TEXT, id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE IF NOT EXISTS game_statistic(patientid INTEGER REFERENCES patients(id), gametime DATE);
CREATE TABLE IF NOT EXISTS settings (

    username TEXT,
    setting_name TEXT NOT NULL,
    total_steps INTEGER NOT NULL CHECK (total_steps > 0),
    first_round_time INTEGER NOT NULL CHECK (first_round_time > 0),
    time_added_per_round INTEGER NOT NULL CHECK (time_added_per_round >= 0),
    pas_gauche INTEGER NOT NULL DEFAULT 5 CHECK (pas_gauche BETWEEN 0 AND 10),
    pas_droite INTEGER NOT NULL DEFAULT 5 CHECK (pas_droite BETWEEN 0 AND 10),
    pas_avant INTEGER NOT NULL DEFAULT 5 CHECK (pas_avant BETWEEN 0 AND 10),
    pas_arriere INTEGER NOT NULL DEFAULT 5 CHECK (pas_arriere BETWEEN 0 AND 10),
    bras_gauche_leve INTEGER NOT NULL DEFAULT 5 CHECK (bras_gauche_leve BETWEEN 0 AND 10),
    bras_droit_leve INTEGER NOT NULL DEFAULT 5 CHECK (bras_droit_leve BETWEEN 0 AND 10),
    deux_bras_leves INTEGER NOT NULL DEFAULT 5 CHECK (deux_bras_leves BETWEEN 0 AND 10)
);

INSERT INTO users (username, passwrd) VALUES ('pi', 'geicar');
INSERT INTO users (username, passwrd) VALUES ('doctor', 'd');
