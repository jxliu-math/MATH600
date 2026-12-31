CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO settings VALUES('simulation','0'),('policy','V1-2026-12-30');
CREATE TABLE watch(
 problem TEXT PRIMARY KEY REFERENCES problem, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
 baseline TEXT NOT NULL, success TEXT, due TEXT NOT NULL, interval_days INTEGER NOT NULL CHECK(interval_days>0),
 keywords TEXT NOT NULL, codes TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1);
CREATE TABLE runs(
 id INTEGER PRIMARY KEY, problem TEXT NOT NULL REFERENCES watch,
 since TEXT NOT NULL, until_time TEXT NOT NULL, recorded TEXT NOT NULL,
 ok INTEGER NOT NULL CHECK(ok IN (0,1)), detail TEXT NOT NULL, task TEXT NOT NULL, results TEXT NOT NULL);
CREATE INDEX run_order ON runs(problem,id);
CREATE TABLE attachments(doc TEXT PRIMARY KEY REFERENCES paper, path TEXT NOT NULL UNIQUE);
PRAGMA user_version=3;
