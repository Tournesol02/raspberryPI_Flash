CREATE TABLE IF NOT EXISTS users(username TEXT, passwrd TEXT, id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE IF NOT EXISTS patients(pname TEXT, id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE IF NOT EXISTS game_statistic(patientid INTEGER REFERENCES patients(id), gametime DATE);
CREATE TABLE IF NOT EXISTS settings (

    username TEXT,
    setting_name TEXT NOT NULL,
    total_steps INTEGER NOT NULL CHECK (total_steps > 0),
    first_round_time INTEGER NOT NULL CHECK (first_round_time > 0),
    time_added_per_round INTEGER NOT NULL CHECK (time_added_per_round >= 0),
    pas_gauche INTEGER NOT NULL CHECK (pas_gauche IN (0, 1)),
    pas_droite INTEGER NOT NULL CHECK (pas_droite IN (0, 1)),
    pas_avant INTEGER NOT NULL CHECK (pas_avant IN (0, 1)),
    pas_arriere INTEGER NOT NULL CHECK (pas_arriere IN (0, 1)),
    bras_gauche_leve INTEGER NOT NULL CHECK (bras_gauche_leve IN (0, 1)),
    bras_droit_leve INTEGER NOT NULL CHECK (bras_droit_leve IN (0, 1)),
    deux_bras_leves INTEGER NOT NULL CHECK (deux_bras_leves IN (0, 1))
);

INSERT INTO users (username, passwrd) VALUES ('pi', 'geicar');
INSERT INTO users (username, passwrd) VALUES ('doctor', 'd');
INSERT INTO patients (pname) VALUES ('A');
INSERT INTO game_statistic (patientid,gametime) VALUES (1,"2024-06-22");
INSERT INTO game_statistic (patientid,gametime) VALUES (1,"2026-07-13");