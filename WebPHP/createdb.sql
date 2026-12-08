CREATE TABLE IF NOT EXISTS users(username TEXT, passwrd TEXT, id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE IF NOT EXISTS patients(pname TEXT, id INTEGER PRIMARY KEY AUTOINCREMENT);

INSERT INTO users (username, passwrd) VALUES ('pi', 'geicar');
INSERT INTO patients (pname) VALUES ('A');

CREATE TABLE IF NOT EXISTS game_statistic(patientid INTEGER REFERENCES patients(id), gametime DATE);
INSERT INTO game_statistic (patientid,gametime) VALUES (1,"2024-06-22");
INSERT INTO game_statistic (patientid,gametime) VALUES (1,"2026-07-13");