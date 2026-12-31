CREATE TABLE msc(code TEXT PRIMARY KEY, parent TEXT REFERENCES msc, en TEXT NOT NULL, zh TEXT, description TEXT);
CREATE INDEX branches ON msc(parent);
CREATE TABLE metadata(version TEXT PRIMARY KEY, source TEXT, sha256 TEXT, imported TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE problem(id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, statement TEXT, scope TEXT, origin TEXT,
 coverage TEXT DEFAULT '未评估', evidence TEXT DEFAULT '');
CREATE TABLE names(key TEXT PRIMARY KEY, label TEXT, problem TEXT REFERENCES problem, relation TEXT);
CREATE TABLE paper(id TEXT PRIMARY KEY, title TEXT NOT NULL, authors TEXT, year INTEGER, url TEXT,
 doi TEXT UNIQUE, arxiv TEXT UNIQUE, version INTEGER, initial TEXT, intrinsic TEXT,
 grade TEXT CHECK(grade IN ('A','B','C','D')), bs INTEGER CHECK(bs IN (0,1)), state TEXT, summary TEXT,
 reason TEXT, policy TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE versions(doc TEXT REFERENCES paper, version INTEGER, seen TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(doc,version));
CREATE TABLE links(doc TEXT REFERENCES paper, problem TEXT REFERENCES problem,
 role TEXT CHECK(role IN ('main','tool','other')), coverage TEXT DEFAULT '未评估', scope TEXT DEFAULT '', evidence TEXT DEFAULT '',
 PRIMARY KEY(doc,problem));
CREATE UNIQUE INDEX main_problem ON links(doc) WHERE role='main';
CREATE TABLE representatives(problem TEXT PRIMARY KEY, doc TEXT NOT NULL, FOREIGN KEY(doc,problem) REFERENCES links);
CREATE TRIGGER valid_rep BEFORE INSERT ON representatives
 WHEN NOT EXISTS (SELECT 1 FROM links JOIN paper ON paper.id=links.doc
 WHERE links.problem=new.problem AND links.doc=new.doc AND grade='A'
 AND (role='main' OR (role='other' AND coverage='充分覆盖' AND evidence<>'')))
 BEGIN SELECT RAISE(ABORT,'代表须为主要 A 或有充分覆盖证据的共享 A'); END;
CREATE TRIGGER no_overwrite BEFORE UPDATE ON representatives BEGIN SELECT RAISE(ABORT,'请使用有历史记录的替换操作'); END;
CREATE TABLE history(problem TEXT REFERENCES problem, old_doc TEXT REFERENCES paper, doc TEXT REFERENCES paper, reason TEXT, recorded TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE subjects(problem TEXT REFERENCES problem, doc TEXT REFERENCES paper, code TEXT REFERENCES msc, priority TEXT, status TEXT,
 CHECK((problem IS NULL)<>(doc IS NULL)));
CREATE INDEX by_code ON subjects(code);
CREATE TABLE exports(path TEXT PRIMARY KEY, digest TEXT);
PRAGMA user_version=1;
