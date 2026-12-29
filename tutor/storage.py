"""All learner queries are scoped to a single authenticated local profile."""
import hashlib
import hmac
import json
import os
import sqlite3
import uuid
import logging
from contextlib import contextmanager, closing
from contextvars import ContextVar
from copy import copy
from threading import Lock
from datetime import date, timedelta
from pathlib import Path

from .catalog import course_for
from .knowledge import LESSONS, TOPICS
from .questions import BANK
from .progress import summarize
from .curriculum import calendar
from .skill_graph import GRAPH, choose_focus, exercise_skill, normalise_state, transition


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)


def normalize_username(name):
    """Return the stable local profile key used for all user scoped records."""
    return str(name or "").strip().casefold()


# A schema upgrade must finish before another profile checks for missing columns.
_schema_lock = Lock()
_reader = ContextVar("tutor_reader", default=(None, None))


class TutorStore:
    def __init__(self, path, uid="local"):
        self.path = Path(path)
        self.uid = normalize_username(uid) or "local"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with _schema_lock, self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, salt BLOB, password BLOB, level INTEGER DEFAULT 0,
                    goal TEXT DEFAULT '掌握 Python 基础', minutes INTEGER DEFAULT 30, assessed INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS lessons (id TEXT PRIMARY KEY, title TEXT, topic TEXT);
                CREATE TABLE IF NOT EXISTS questions (id TEXT PRIMARY KEY, topic TEXT, title TEXT, kind TEXT);
                CREATE TABLE IF NOT EXISTS generated (uid TEXT, id TEXT, payload TEXT, PRIMARY KEY(uid,id));
                CREATE TABLE IF NOT EXISTS plan (uid TEXT, lesson TEXT, due TEXT, done INTEGER DEFAULT 0,
                    PRIMARY KEY(uid,lesson));
                CREATE TABLE IF NOT EXISTS submissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, exercise_id TEXT, passed INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS mistakes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, exercise_id TEXT, title TEXT, error_type TEXT,
                    root_cause TEXT, skills_json TEXT, course_title TEXT, course_url TEXT, detail TEXT DEFAULT '',
                    mastered INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS code_records (
                    attempt INTEGER PRIMARY KEY, uid TEXT, source TEXT, report TEXT);
                CREATE TABLE IF NOT EXISTS mastery (
                    uid TEXT, topic TEXT, score REAL, attempts INTEGER, correct INTEGER, last_day TEXT,
                    current_level INTEGER DEFAULT 1, streak_correct INTEGER DEFAULT 0, streak_wrong INTEGER DEFAULT 0,
                    PRIMARY KEY(uid,topic));
                CREATE TABLE IF NOT EXISTS skill_state (
                    uid TEXT, topic TEXT, subskill TEXT, level INTEGER DEFAULT 0,
                    attempts INTEGER DEFAULT 0, independent_checks INTEGER DEFAULT 0,
                    transfer_checks INTEGER DEFAULT 0, misconceptions TEXT DEFAULT '[]',
                    next_action TEXT DEFAULT 'diagnose', last_evidence TEXT DEFAULT '',
                    seen_checks TEXT DEFAULT '[]', updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(uid,topic,subskill));
                CREATE TABLE IF NOT EXISTS skill_events (
                    id INTEGER PRIMARY KEY, uid TEXT, topic TEXT, subskill TEXT, item TEXT,
                    passed INTEGER, assisted INTEGER, transfer INTEGER, review INTEGER, attempt INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE INDEX IF NOT EXISTS skill_events_by_user ON skill_events(uid,topic,subskill);
                CREATE INDEX IF NOT EXISTS skill_events_attempt ON skill_events(uid,attempt);
                CREATE TABLE IF NOT EXISTS submission_receipts (
                    uid TEXT NOT NULL, ticket TEXT NOT NULL, fingerprint TEXT NOT NULL,
                    results TEXT NOT NULL, PRIMARY KEY(uid,ticket));
                CREATE TABLE IF NOT EXISTS pending_plans (
                    uid TEXT PRIMARY KEY, revision TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS local_mode (uid TEXT PRIMARY KEY, enabled INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY, uid TEXT, channel TEXT, role TEXT, content TEXT, code TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS memories (uid TEXT PRIMARY KEY, note TEXT);
                CREATE TABLE IF NOT EXISTS creations (
                    uid TEXT, project TEXT, source TEXT, stdin TEXT, note TEXT,
                    ran INTEGER DEFAULT 0, changed INTEGER DEFAULT 0, solved INTEGER DEFAULT 0,
                    feature TEXT DEFAULT '', updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(uid, project));
                CREATE TABLE IF NOT EXISTS study_work (
                    uid TEXT, kind TEXT, item TEXT, start_at INTEGER, minutes INTEGER, day TEXT,
                    PRIMARY KEY(uid,kind,item,start_at));
                CREATE TABLE IF NOT EXISTS practice_help (
                    uid TEXT, exercise TEXT, day TEXT, depth INTEGER, PRIMARY KEY(uid,exercise));
                CREATE TABLE IF NOT EXISTS preferences (uid TEXT PRIMARY KEY, auto_memory INTEGER DEFAULT 1);
                CREATE TABLE IF NOT EXISTS assessments (uid TEXT PRIMARY KEY, result TEXT);
                CREATE TABLE IF NOT EXISTS stats (uid TEXT, day TEXT, seconds INTEGER DEFAULT 0, PRIMARY KEY(uid,day));
            """)
            for table, fields in {
                "submissions": {"score": "INTEGER", "answer": "TEXT DEFAULT ''", "seconds": "INTEGER DEFAULT 0",
                                "hints": "INTEGER DEFAULT 0", "topic": "TEXT DEFAULT ''"},
                "mistakes": {"source": "TEXT DEFAULT ''", "due": "TEXT", "round": "INTEGER DEFAULT 0"},
                "code_records": {"uid": "TEXT NOT NULL DEFAULT 'local'", "source": "TEXT DEFAULT ''",
                                 "report": "TEXT DEFAULT ''"},
                "mastery": {"current_level": "INTEGER NOT NULL DEFAULT 1",
                            "streak_correct": "INTEGER NOT NULL DEFAULT 0",
                            "streak_wrong": "INTEGER NOT NULL DEFAULT 0"},
                "creations": {"verified": "INTEGER DEFAULT 0", "checked": "INTEGER DEFAULT 0"},
                "skill_state": {"seen_checks": "TEXT DEFAULT '[]'"},
                "messages": {"turn_id": "TEXT", "exercise_id": "TEXT NOT NULL DEFAULT ''",
                             "hint_level": "INTEGER NOT NULL DEFAULT 0",
                             "guide_json": "TEXT NOT NULL DEFAULT '{}'"},
            }.items():
                if table in ("submissions", "mistakes"):
                    fields["uid"] = "TEXT NOT NULL DEFAULT 'local'"
                existing = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
                for key, column in fields.items():
                    if key not in existing:
                        db.execute(f"ALTER TABLE {table} ADD COLUMN {key} {column}")
                index_columns = {
                    "creations": "uid,project",
                    "code_records": "uid,attempt",
                    "mastery": "uid,topic",
                    "messages": "uid,channel,id",
                    "skill_state": "uid,topic,subskill",
                }.get(table, "uid,exercise_id")
                db.execute(f"CREATE INDEX IF NOT EXISTS {table}_user ON {table}({index_columns})")
            db.execute("INSERT OR IGNORE INTO users(id) VALUES ('local')")
            existing_user = db.execute("SELECT id FROM users WHERE lower(id)=lower(?) LIMIT 1", (self.uid,)).fetchone()
            if existing_user:
                self.uid = existing_user["id"]
            db.execute("INSERT OR IGNORE INTO users(id) VALUES (?)", (self.uid,))
            db.executemany("INSERT OR REPLACE INTO lessons VALUES(?,?,?)",
                           [(x["id"], x["title"], TOPICS[x["id"]]) for x in LESSONS])
            db.executemany("INSERT OR REPLACE INTO questions VALUES(?,?,?,?)",
                           [(x["id"], x["skill"], x["title"], x["kind"]) for x in BANK.values()])

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=12)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @contextmanager
    def read_scope(self):
        """Reuse a read-only connection for one render, without caching query results."""
        owner, current = _reader.get()
        if owner is self:
            yield current
            return
        with closing(sqlite3.connect(self.path, timeout=12, isolation_level=None)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            token = _reader.set((self, db))
            try:
                yield db
            finally:
                _reader.reset(token)

    def rows(self, sql, *params):
        with self.read_scope() as db:
            return [dict(r) for r in db.execute(sql, (self.uid, *params))]

    def write(self, sql, *params):
        with self.db() as db:
            return db.execute(sql, (self.uid, *params)).lastrowid

    def existing_profile(self, name):
        """Bind to an existing account in this initialized database after login."""
        with self.read_scope() as db:
            row = db.execute("SELECT id FROM users WHERE lower(id)=lower(?)",
                             (normalize_username(name),)).fetchone()
        if row is None:
            raise LookupError("该档案不存在，请重新登录。")
        profile = copy(self)
        profile.uid = row["id"]
        return profile

    def register(self, name, password):
        name = normalize_username(name)
        if name == "local" or not 1 <= len(name) <= 30 or len(password) < 6:
            return False
        salt = os.urandom(16)
        password_hash = digest(password, salt)
        with self.db() as db:
            if db.execute("SELECT 1 FROM users WHERE lower(id)=lower(?)", (name,)).fetchone():
                return False
            return db.execute("INSERT OR IGNORE INTO users(id,salt,password) VALUES(?,?,?)",
                              (name, salt, password_hash)).rowcount == 1

    def authenticate(self, name, password):
        name = normalize_username(name)
        with self.read_scope() as db:
            user = db.execute("SELECT * FROM users WHERE lower(id)=lower(?)", (name,)).fetchone()
            return bool(user and user["salt"] and hmac.compare_digest(user["password"], digest(password, user["salt"])))

    def profile(self):
        return self.rows("SELECT id,level,goal,minutes,assessed FROM users WHERE id=?")[0]

    def assessment(self):
        rows = self.rows("SELECT result FROM assessments WHERE uid=?")
        return json.loads(rows[0]["result"]) if rows else None

    def configure(self, level, goal, minutes, assessment=None):
        with self.db() as db:
            db.execute("UPDATE users SET level=?,goal=?,minutes=?,assessed=1 WHERE id=?",
                       (level, goal, minutes, self.uid))
            if assessment is not None:
                db.execute("INSERT OR REPLACE INTO assessments VALUES(?,?)",
                           (self.uid, json.dumps(assessment, ensure_ascii=False)))
        self.replan()

    def schedule(self, *, evidence=None):
        with self.read_scope():
            return self._schedule(evidence)

    def _schedule(self, evidence):
        done = {r["lesson"] for r in self.plan() if r["done"]}
        if evidence is None:
            evidence = self.mastery()
        weak = set((self.assessment() or {}).get("weak", [])) - {r["topic"] for r in evidence}
        weak.update(r["topic"] for r in evidence if r["unresolved"])
        work = self.rows("SELECT * FROM study_work WHERE uid=?",)
        return calendar(self.profile(), done, weak, work, self.list_mistakes(False))

    def pending_plan(self):
        rows = self.rows("SELECT revision FROM pending_plans WHERE uid=?")
        return rows[0]["revision"] if rows else None

    def refresh_plan(self):
        """A committed grade remains final even if its derived plan is unavailable."""
        try:
            self.replan()
        except Exception:
            logging.getLogger(__name__).warning("Plan refresh deferred after submission")
            return False
        return True

    def replan(self):
        revision = self.pending_plan()
        tasks = self.schedule()
        # A lesson split into several blocks keeps the first scheduled day.
        planned = {}
        for task in tasks:
            if task["kind"] == "lesson":
                planned.setdefault(task["item"], task["day"])
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT revision FROM pending_plans WHERE uid=?", (self.uid,)).fetchone()
            if (current[0] if current else None) != revision:
                return  # A newer submission owns the pending work.
            if revision is not None:
                db.execute("DELETE FROM pending_plans WHERE uid=?", (self.uid,))
            previous = db.execute("SELECT lesson,due FROM plan WHERE uid=? AND done=0 ORDER BY due,rowid",
                                  (self.uid,)).fetchall()
            if [tuple(row) for row in previous] == list(planned.items()):
                return
            db.execute("DELETE FROM plan WHERE uid=? AND done=0", (self.uid,))
            db.executemany("INSERT OR IGNORE INTO plan VALUES(?,?,?,0)",
                           [(self.uid, key, day) for key, day in planned.items()])

    def finish_block(self, task):
        if task["day"] != date.today().isoformat() or task["kind"] == "review":
            return
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO study_work VALUES(?,?,?,?,?,?)",
                       (self.uid, task["kind"], task["item"], task["offset"], task["minutes"], task["day"]))
            if task["kind"] == "lesson" and task["offset"] + task["minutes"] >= task["total"]:
                db.execute("INSERT OR REPLACE INTO plan VALUES(?,?,?,1)", (self.uid, task["item"], task["day"]))
        self.replan()

    def plan(self):
        return self.rows("SELECT * FROM plan WHERE uid=? ORDER BY done,due,rowid")

    def complete(self, lesson):
        if any(t["lesson"] == lesson and t["done"] for t in self.plan()):
            return
        from .knowledge import LESSON_BY_ID
        used = self.rows("SELECT coalesce(sum(minutes),0) n FROM study_work WHERE uid=? AND item=? AND kind='lesson'", lesson)[0]["n"]
        left = max(0, LESSON_BY_ID[lesson]["minutes"] - used)
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO plan VALUES(?,?,date('now','localtime'),1)", (self.uid, lesson))
            db.execute("INSERT OR IGNORE INTO study_work VALUES(?,?,?,?,?,date('now','localtime'))",
                       (self.uid, 'lesson', lesson, used, left))
        self.replan()

    def record_submission(self, exercise_id, passed):
        self.write("INSERT INTO submissions(uid,exercise_id,passed) VALUES(?,?,?)", exercise_id, int(passed))

    def add_mistake(self, exercise_id, title, error_type, root_cause, skills, course_title, course_url, detail=""):
        self.write("""INSERT INTO mistakes(uid,exercise_id,title,error_type,root_cause,skills_json,
                   course_title,course_url,detail) VALUES(?,?,?,?,?,?,?,?,?)""",
                   exercise_id, title, error_type, root_cause, json.dumps(skills), course_title, course_url, detail)

    def list_mistakes(self, include_mastered=True, due_only=False):
        clauses = ["uid=?"]
        params = []
        if due_only or not include_mastered:
            clauses.append("mastered=0")
        if due_only:
            clauses.append("(due IS NULL OR due<=date('now','localtime'))")
        return self.rows(f"SELECT * FROM mistakes WHERE {' AND '.join(clauses)} ORDER BY id DESC", *params)

    def mark_mastered(self, mistake_id, mastered=True):
        self.write("UPDATE mistakes SET mastered=?2,due=date('now','localtime') WHERE uid=?1 AND id=?3",
                   int(mastered), mistake_id)
        if self.profile()["assessed"]:
            self.replan()

    def knowledge_counts(self):
        from collections import Counter
        return dict(Counter(skill for x in self.list_mistakes(False) for skill in json.loads(x["skills_json"])))

    def history(self):
        return self.rows("""SELECT s.*,date(s.created_at,'localtime') AS day, c.source,c.report
            FROM submissions s LEFT JOIN code_records c ON c.attempt=s.id AND c.uid=s.uid
            WHERE s.uid=? ORDER BY s.id DESC""")

    def attempt_overview(self):
        # Reports and recommendations need scores, never the source or judge transcript.
        return self.rows("""SELECT id,exercise_id,passed,created_at,date(created_at,'localtime') day,
            score,seconds,hints,topic FROM submissions WHERE uid=? ORDER BY id DESC""")

    def mastery(self, details=False):
        attempts = self.rows("""SELECT s.exercise_id,s.hints,s.passed,date(s.created_at,'localtime') day,
            coalesce(e.review,0) review FROM submissions s LEFT JOIN skill_events e
            ON e.attempt=s.id AND e.uid=s.uid WHERE s.uid=? AND s.score IS NOT NULL ORDER BY s.id""")
        return sorted(summarize(attempts, self.bank(), details), key=lambda r: (r["score"], r["last_day"]))

    def skill_states(self, topic=""):
        if topic:
            return self.rows("SELECT * FROM skill_state WHERE uid=? AND topic=? ORDER BY level,subskill", topic)
        return self.rows("SELECT * FROM skill_state WHERE uid=? ORDER BY level,updated_at")

    def focus_skill(self, topic="", subskill=""):
        rows = self.skill_states(topic)
        if topic and subskill in GRAPH.get(topic, ()):
            row = next((r for r in rows if r["subskill"] == subskill), None)
            return normalise_state(row, topic, subskill)
        if not rows and not topic:
            lesson = next((x["lesson"] for x in self.plan() if not x["done"]), "")
            topic = TOPICS.get(lesson, "循环")
        return choose_focus(rows, topic)

    def _update_skill(self, db, topic, subskill, event=None, attempt=None):
        if subskill not in GRAPH.get(topic, ()):
            return None
        if event:
            event = dict(event)
        key = (self.uid, topic, subskill)
        row = db.execute("SELECT * FROM skill_state WHERE uid=? AND topic=? AND subskill=?", key).fetchone()
        state = normalise_state(row, topic, subskill)
        if event:
            seen = set(state["seen_checks"])
            if attempt and event["key"] not in seen and any(k.startswith("exercise:") for k in seen):
                event["transfer"] = True
            state = transition(state, event, seen)
            db.execute("""INSERT INTO skill_events(uid,topic,subskill,item,passed,assisted,transfer,review,attempt)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                       (*key, event["key"], event["passed"], event["assisted"], event["transfer"],
                        event.get("review", False), attempt))
        db.execute("""INSERT OR REPLACE INTO skill_state
            (uid,topic,subskill,level,attempts,independent_checks,transfer_checks,misconceptions,
             next_action,last_evidence,seen_checks,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)""",
                   (*key, state["level"], state["attempts"], state["independent_checks"], state["transfer_checks"],
                    json.dumps(state["misconceptions"], ensure_ascii=False), state["next_action"], state["last_evidence"],
                    json.dumps(state["seen_checks"], ensure_ascii=False)))
        return state

    def record_tutoring_state(self, guide, topic=""):
        if guide.get("mode") not in {"concept", "model", "quiz", "debug", "quick"} or guide.get("resumed"):
            return None
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            return self._update_skill(db, guide.get("topic") or topic, guide.get("subskill"), guide.get("event"))

    def learning_indicators(self):
        # One primary skill event per submission. Only the first due attempt
        # counts for a given review day, even after immediate corrections.
        submissions = self.rows("SELECT passed,hints FROM submissions WHERE uid=? AND score IS NOT NULL")
        events = self.rows("""SELECT item,attempt,review,transfer,passed,assisted,date(created_at,'localtime') AS day
                              FROM skill_events WHERE uid=? ORDER BY id""")
        transfers = [r for r in events if r["transfer"]]
        first, final = {}, {}
        for row in events:
            key = (row["item"], row["day"])
            if row["review"]:
                first.setdefault(key, row)
            if key in first and row["attempt"] is not None:
                final[key] = row
        corrected = [k for k, r in first.items() if not r["passed"]]
        return {
            "独立完成率": (sum(bool(r["passed"] and not r["hints"]) for r in submissions), len(submissions)),
            "提示使用率": (sum(bool(r["hints"]) for r in submissions), len(submissions)),
            "迁移题正确率": (sum(r["passed"] for r in transfers), len(transfers)),
            "到期复习保持率": (sum(bool(r["passed"] and not r["assisted"]) for r in first.values()), len(first)),
            "复习日最终通过率": (sum(r["passed"] for r in final.values()), len(final)),
            "当日纠错率": (sum(final[k]["passed"] for k in corrected if k in final), len(corrected)),
        }

    def hint_depths(self):
        return {r["exercise"]: r["depth"] for r in self.rows(
            "SELECT exercise,depth FROM practice_help WHERE uid=? AND day=date('now','localtime')")}

    def hint_depth(self, key):
        rows = self.rows("SELECT depth FROM practice_help WHERE uid=? AND exercise=? AND day=date('now','localtime')", key)
        return rows[0]["depth"] if rows else 0

    def _note_hint(self, db, key, depth):
        if key and depth:
            db.execute("""INSERT INTO practice_help VALUES(?,?,date('now','localtime'),?)
                ON CONFLICT(uid,exercise) DO UPDATE SET day=excluded.day,
                depth=CASE WHEN day=excluded.day THEN max(depth,excluded.depth) ELSE excluded.depth END""",
                (self.uid, key, max(0, min(4, depth))))

    def note_hint(self, key, depth):
        if key and depth:
            with self.db() as db:
                self._note_hint(db, key, depth)

    def submit(self, q, answer, result, hints, seconds, *, ticket=None):
        return self.submit_group([(q, answer, result, hints, seconds)], ticket=ticket)[q["id"]]

    @staticmethod
    def fingerprint(answers):
        data = json.dumps(answers, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(data.encode()).hexdigest()

    def receipt(self, ticket, fingerprint, db=None):
        if not ticket:
            return None
        if db is None:
            with self.read_scope() as conn:
                return self.receipt(ticket, fingerprint, conn)
        row = db.execute("SELECT fingerprint,results FROM submission_receipts WHERE uid=? AND ticket=?",
                         (self.uid, ticket)).fetchone()
        if row is None:
            return None
        if row["fingerprint"] != fingerprint:
            raise ValueError("这份答卷已经交过，答案有变化，请开始新一轮练习。")
        return json.loads(row["results"])

    def submit_group(self, entries, *, ticket=None):
        with self.read_scope():
            return self._submit_group(entries, ticket=ticket)

    def _submit_group(self, entries, *, ticket=None):
        """The receipt, score, evidence and refresh request share one commit."""
        entries = list(entries)
        if not entries or len({q["id"] for q, *_ in entries}) != len(entries):
            raise ValueError("题组不能为空或包含重复题目。")
        results = {q["id"]: r for q, _, r, _, _ in entries}
        fingerprint = self.fingerprint([(q["id"], a) for q, a, *_ in entries]) if ticket else None
        today = date.today()
        assessed = self.profile()["assessed"]
        practices = {}
        if assessed:
            for t in self.schedule():
                if t["day"] == today.isoformat() and t["kind"] == "practice":
                    practices.setdefault(TOPICS[t["item"]], t)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = self.receipt(ticket, fingerprint, db)
            if prior is not None:
                return prior
            for q, answer, result, hints, seconds in entries:
                self._record_answer(db, q, answer, result, hints, seconds, today, practices.get(q["skill"]))
            if ticket:
                db.execute("INSERT INTO submission_receipts VALUES(?,?,?,?)",
                           (self.uid, ticket, fingerprint, json.dumps(results, ensure_ascii=False)))
            if assessed:
                db.execute("INSERT OR REPLACE INTO pending_plans VALUES(?,?)", (self.uid, uuid.uuid4().hex))
        if assessed:
            self.refresh_plan()
        return results

    def _record_answer(self, db, q, answer, result, hints, seconds, today, practice):
        passed = int(result["passed"])
        uid, key = self.uid, q["id"]
        help_row = db.execute("SELECT depth FROM practice_help WHERE uid=? AND exercise=? AND day=date('now','localtime')",
                              (uid, key)).fetchone()
        hints = max(hints, help_row["depth"] if help_row else 0)
        attempt = db.execute("""INSERT INTO submissions(uid,exercise_id,passed,answer,score,hints,seconds,topic)
            VALUES (?,?,?,?,?,?,?,?)""", (uid, key, passed, answer, result["score"], hints, seconds, q["skill"])).lastrowid
        if "tests" in q:
            db.execute("INSERT INTO code_records(attempt,uid,source,report) VALUES (?,?,?,?)",
                       (attempt, uid, answer, json.dumps(result, ensure_ascii=False)))
        old = db.execute("""SELECT * FROM mistakes
            WHERE uid=? AND exercise_id=? AND mastered=0 ORDER BY id DESC LIMIT 1""", (uid, key)).fetchone()
        review = bool(old and (old["due"] or "") <= today.isoformat())
        topic = q["skill"]
        event = dict(passed=bool(passed), key="exercise:" + key, assisted=bool(hints),
                     review=review, transfer=False, point=result.get("error") or exercise_skill(q, topic))
        self._update_skill(db, topic, exercise_skill(q, topic), event, attempt)
        if review:
            db.execute("INSERT OR IGNORE INTO study_work VALUES(?,?,?,?,?,?)",
                       (uid, "review", key, attempt, 5, today.isoformat()))
        elif practice:
            db.execute("INSERT OR IGNORE INTO study_work VALUES(?,?,?,?,?,?)",
                       (uid, "practice", practice["item"], practice["offset"], practice["minutes"], today.isoformat()))
        if not passed:
            course, url = course_for(q["skill"])
            if old:
                db.execute("""UPDATE mistakes SET title=?,error_type=?,root_cause=?,skills_json=?,course_title=?,
                    course_url=?,detail=?,source=?,due=?,round=0,mastered=0,created_at=CURRENT_TIMESTAMP
                    WHERE id=? AND uid=?""", (q["title"], result["error"], result["feedback"],
                    json.dumps(q["skills"]), course, url, result.get("detail", ""), answer,
                    (today + timedelta(days=1)).isoformat(), old["id"], uid))
            else:
                db.execute("""INSERT INTO mistakes(uid,exercise_id,title,error_type,root_cause,skills_json,course_title,
                    course_url,detail,source,due) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (uid, key, q["title"], result["error"], result["feedback"], json.dumps(q["skills"]), course,
                     url, result.get("detail", ""), answer, (today + timedelta(days=1)).isoformat()))
        elif old and hints:
            db.execute("UPDATE mistakes SET due=? WHERE id=? AND uid=?",
                       ((today + timedelta(days=1)).isoformat(), old["id"], uid))
        elif old and not old["mastered"] and (old["round"] == 0 or (old["due"] or "") <= today.isoformat()):
            stage = old["round"] + 1
            due = today + timedelta(days=3 if stage == 1 else 7)
            db.execute("UPDATE mistakes SET round=?,due=?,mastered=? WHERE id=? AND uid=?",
                       (stage, due.isoformat(), int(stage >= 3), old["id"], uid))

    def tick(self, seconds):
        if seconds <= 0:
            return
        self.write("""INSERT INTO stats VALUES(?,date('now','localtime'),?)
                   ON CONFLICT(uid,day) DO UPDATE SET seconds=seconds+excluded.seconds""", seconds)

    def times(self):
        return {x["day"]: x["seconds"] for x in self.rows("SELECT * FROM stats WHERE uid=?",)}

    def messages(self, channel, limit=16):
        rows = self.rows("""SELECT *, date(created_at,'localtime') AS day FROM messages
                         WHERE uid=? AND channel=? ORDER BY id DESC LIMIT ?""",
                         channel, max(1, min(limit, 64)))
        recent = []
        for row in rows:
            row["guide"] = json.loads(row.pop("guide_json"))
            recent.append(row)
            if row["guide"].get("resumed"):
                break
        if len(recent) > 1 and recent[-1]["turn_id"] and recent[-1]["role"] == "assistant":
            recent.pop()  # Never include half of a paired turn at the history boundary.
        return recent[::-1]

    def _message(self, db, channel, role, content, code="", exercise_id="", hint_level=0, guide=None, turn=None):
        self._note_hint(db, exercise_id, hint_level)
        db.execute("""INSERT INTO messages(uid,channel,role,content,code,exercise_id,hint_level,guide_json,turn_id)
                      VALUES(?,?,?,?,?,?,?,?,?)""",
                   (self.uid, channel, role, content, code, exercise_id, hint_level,
                    json.dumps(guide or {}, ensure_ascii=False), turn))

    def chat(self, channel, role, content, code="", exercise_id="", hint_level=0, guide=None):
        with self.db() as db:
            self._message(db, channel, role, content, code, exercise_id, hint_level, guide)

    def chat_turn(self, channel, question, code, reply, *, previous_id, guide, exercise_id="", hint_level=0):
        """Reject stale context before writing either message or learning evidence."""
        turn = uuid.uuid4().hex
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            last = db.execute("SELECT MAX(id) FROM messages WHERE uid=? AND channel=?",
                              (self.uid, channel)).fetchone()[0]
            if last != previous_id:
                return False
            if guide.get("mode") in {"concept", "model", "quiz", "debug", "quick"} and not guide.get("resumed"):
                state = self._update_skill(db, guide.get("topic"), guide.get("subskill"), guide.get("event"))
                if state:
                    guide.setdefault("protocol", {})["evidence"] = guide.get("evidence") or state["last_evidence"]
                    guide["mastery_level"] = state["level"]
            self._message(db, channel, "user", question, code, turn=turn)
            self._message(db, channel, "assistant", reply, exercise_id=exercise_id, hint_level=hint_level,
                          guide=guide, turn=turn)
        return True

    def conversations(self):
        """Only return the signed-in learner's tutor channels, newest first."""
        return self.rows("""WITH threads AS (
            SELECT channel, MAX(id) latest, MAX(created_at) updated, COUNT(*) total,
                   MIN(CASE WHEN role='user' THEN id END) first_question
            FROM messages WHERE uid=? AND (channel='tutor' OR channel LIKE 'tutor:%')
            GROUP BY channel)
            SELECT t.*,substr(m.content,1,18) title FROM threads t
            LEFT JOIN messages m ON m.id=t.first_question ORDER BY t.latest DESC""")

    def clear_channel(self, channel):
        self.write("DELETE FROM messages WHERE uid=? AND channel=?", channel)

    def session_status(self):
        return self.rows("""SELECT assessed, coalesce(enabled,0) local_only,
            p.revision pending FROM users u LEFT JOIN local_mode m ON m.uid=u.id
            LEFT JOIN pending_plans p ON p.uid=u.id WHERE u.id=?""")[0]

    def local_only(self):
        rows = self.rows("SELECT enabled FROM local_mode WHERE uid=?")
        return bool(rows and rows[0]["enabled"])

    def set_local_only(self, enabled):
        self.write("INSERT OR REPLACE INTO local_mode VALUES(?,?)", int(enabled))

    def memory(self):
        return next((x["note"] for x in self.rows("SELECT note FROM memories WHERE uid=?")), "")

    def auto_memory(self):
        rows = self.rows("SELECT auto_memory FROM preferences WHERE uid=?")
        return not rows or bool(rows[0]["auto_memory"])

    def learning_memory(self):
        if not self.auto_memory():
            return self.memory()
        return self.activity_summary() + "\n" + self.memory()

    def activity_summary(self):
        """Build a small factual memory from saved activity for personalized tutoring."""
        profile = self.profile()
        mastery = self.mastery()
        weak = [f"{row['topic']}({row['score']:.0f})" for row in mastery if row["unresolved"]][:5]
        mistakes = self.list_mistakes(False)
        error_counts = {}
        for row in mistakes:
            error_counts[row["error_type"]] = error_counts.get(row["error_type"], 0) + 1
        common = sorted(error_counts.items(), key=lambda item: (-item[1], item[0]))[:3]
        hints = self.rows("SELECT hints FROM submissions WHERE uid=? ORDER BY id DESC LIMIT 8")
        hint_avg = round(sum(int(x["hints"] or 0) for x in hints) / len(hints), 1) if hints else 0
        parts = [f"学习目标：{profile['goal']}", f"当前等级：{profile['level'] or '未测评'}",
                 f"平均提示等级：{hint_avg}"]
        if weak:
            parts.append("薄弱知识点：" + "、".join(weak))
        if common:
            parts.append("常见错误：" + "、".join(f"{key}({count})" for key, count in common))
        return "。".join(parts)

    def save_memory(self, note, automatic=None):
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO memories VALUES(?,?)", (self.uid, note))
            if automatic is not None:
                db.execute("INSERT OR REPLACE INTO preferences VALUES(?,?)", (self.uid, int(automatic)))

    def clear_memory(self):
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO preferences VALUES(?,0)", (self.uid,))
            for table in ("memories", "messages"):
                db.execute(f"DELETE FROM {table} WHERE uid=?", (self.uid,))

    def project_progress(self):
        """Only the workshop needs full source, standard input and notes."""
        return {row["project"]: row for row in self.rows(
            "SELECT project,verified,checked FROM creations WHERE uid=? ORDER BY updated_at DESC, rowid DESC")}

    def mistake_counts(self):
        return self.rows("""SELECT error_type AS 错误类型, count(*) AS 错题数 FROM mistakes
            WHERE uid=? GROUP BY error_type ORDER BY count(*) DESC, error_type""")

    def creations(self):
        return {row["project"]: row for row in self.rows(
            "SELECT * FROM creations WHERE uid=? ORDER BY updated_at DESC, rowid DESC")}

    def save_creation(self, project, source, stdin, note, feature, *, ran=False, changed=False, solved=False,
                      verified=False, checked=False):
        """Retain historical wins while certification belongs only to the saved version."""
        self.write("""INSERT INTO creations(uid,project,source,stdin,note,feature,ran,changed,solved,verified,checked)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?)
                      ON CONFLICT(uid,project) DO UPDATE SET
                          source=excluded.source, stdin=excluded.stdin, note=excluded.note, feature=excluded.feature,
                          ran=excluded.ran, changed=excluded.changed, solved=max(creations.solved,excluded.solved),
                          verified=excluded.verified, checked=excluded.checked, updated_at=CURRENT_TIMESTAMP""",
                   project, source, stdin, note, feature, int(ran), int(changed), int(solved), int(verified), int(checked))

    def clear_learning_data(self):
        """Delete this profile's learning records while retaining the account."""
        tables = ("pending_plans", "submission_receipts", "study_work", "practice_help", "generated", "plan", "submissions", "mistakes", "code_records", "creations",
                  "mastery", "skill_state", "skill_events", "messages", "memories", "stats", "assessments", "preferences")
        with self.db() as db:
            for table in tables:
                db.execute(f"DELETE FROM {table} WHERE uid=?", (self.uid,))
            db.execute("UPDATE users SET assessed=0,level=0,minutes=30,goal='掌握 Python 基础' WHERE id=?", (self.uid,))

    def bank(self):
        return {**BANK, **{x["id"]: json.loads(x["payload"]) for x in self.rows("SELECT * FROM generated WHERE uid=?")}}

    def save_question(self, q):
        from .generation import check_question

        check_question(q, self.bank())
        self.write("INSERT INTO generated VALUES(?,?,?)", q["id"], json.dumps(q, ensure_ascii=False))
