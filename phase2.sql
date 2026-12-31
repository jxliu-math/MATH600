CREATE TABLE courses(
 id TEXT PRIMARY KEY, problem TEXT NOT NULL REFERENCES problem, doc TEXT NOT NULL REFERENCES paper,
 title TEXT NOT NULL, plan TEXT NOT NULL, budget INTEGER NOT NULL CHECK(budget>0),
 state TEXT NOT NULL CHECK(state IN ('待开始','进行中','待验收','未完成','已完成')),
 created TEXT DEFAULT CURRENT_TIMESTAMP, finished TEXT, UNIQUE(problem,doc));
CREATE UNIQUE INDEX one_course ON courses(problem) WHERE state!='已完成';
CREATE TABLE lessons(
 course TEXT REFERENCES courses, seq INTEGER, title TEXT, minutes INTEGER CHECK(minutes>0),
 path TEXT UNIQUE, papers TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(course,seq));
CREATE TABLE notes(
 path TEXT PRIMARY KEY, doc TEXT REFERENCES paper, kind TEXT NOT NULL, course TEXT REFERENCES courses,
 title TEXT, locator TEXT, gaps TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE UNIQUE INDEX one_summary ON notes(doc,kind) WHERE kind IN ('A','B','B-S');
CREATE TABLE assessments(
 course TEXT REFERENCES courses, problem TEXT REFERENCES problem, role TEXT, coverage TEXT,
 scope TEXT, evidence TEXT, gaps TEXT, path TEXT REFERENCES notes, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE decisions(
 id INTEGER PRIMARY KEY, event TEXT, target TEXT, detail TEXT, policy TEXT DEFAULT 'V1-2026-12-30',
 created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TRIGGER freeze_rep BEFORE DELETE ON representatives
 WHEN EXISTS(SELECT 1 FROM courses WHERE problem=old.problem AND state IN ('进行中','待验收'))
 BEGIN SELECT RAISE(ABORT,'先处理正在进行的课程'); END;
PRAGMA user_version=2;
