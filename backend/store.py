"""SQLite store: versioned migrations, tender packs, ingestion jobs, FTS5 retrieval and the legacy fact graph.

Every tender-mode read is scoped through ``pack_documents`` membership. Legacy endpoints use the
default pack only. A pack is a local organizational boundary, not an access-control mechanism.
"""
import json
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

DEFAULT_PACK = "default"
SCHEMA_VERSION = 5
VISIBLE_STATES = ("ready", "partial")
ACTIVE_JOB_STATES = ("queued", "processing")
LEGACY_REUPLOAD_WARNING = ("Indexed before original files were stored: stored text is shown, "
                           "re-upload the original file to enable page viewing.")


def canon(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"[^\w]+", " ", text, flags=re.UNICODE).strip()


# Version 1 is the Day-1 starter schema, unchanged so existing databases open as-is.
V1_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS documents (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL,
        page_count INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        page_num INTEGER NOT NULL, content TEXT NOT NULL)""",
    "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(content, chunk_id UNINDEXED, tokenize='unicode61')",
    """CREATE TABLE IF NOT EXISTS facts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, predicate TEXT NOT NULL, object TEXT NOT NULL,
        subject_key TEXT NOT NULL, object_key TEXT NOT NULL, evidence TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS idx_facts_subject ON facts(subject_key)",
    "CREATE INDEX IF NOT EXISTS idx_facts_object ON facts(object_key)",
]

V2_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS packs (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, is_default INTEGER NOT NULL DEFAULT 0,
        model_assist INTEGER NOT NULL DEFAULT 0, links_dirty INTEGER NOT NULL DEFAULT 1,
        rules_version INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""",
    "INSERT OR IGNORE INTO packs(id, name, is_default) VALUES ('default', 'Default pack (legacy)', 1)",
    """CREATE TABLE IF NOT EXISTS pack_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pack_id TEXT NOT NULL REFERENCES packs(id) ON DELETE CASCADE,
        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        display_name TEXT NOT NULL, tender_id TEXT, doc_role TEXT, issuer TEXT, amendment_no INTEGER,
        issue_date TEXT, issue_date_evidence TEXT, effective_date TEXT, effective_date_evidence TEXT,
        meta TEXT NOT NULL DEFAULT '{}', extraction_state TEXT NOT NULL DEFAULT 'ready',
        warnings TEXT NOT NULL DEFAULT '[]', version INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(pack_id, document_id))""",
    "CREATE INDEX IF NOT EXISTS idx_pack_documents_doc ON pack_documents(document_id)",
    "CREATE INDEX IF NOT EXISTS idx_chunks_document ON chunks(document_id)",
    """CREATE TABLE IF NOT EXISTS pages (
        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        page_num INTEGER NOT NULL, text TEXT NOT NULL, status TEXT NOT NULL,
        PRIMARY KEY(document_id, page_num))""",
    """CREATE TABLE IF NOT EXISTS ingest_jobs (
        id TEXT PRIMARY KEY, pack_id TEXT NOT NULL REFERENCES packs(id) ON DELETE CASCADE,
        digest TEXT NOT NULL, filename TEXT NOT NULL, state TEXT NOT NULL, document_id TEXT,
        attempts INTEGER NOT NULL DEFAULT 0, size_bytes INTEGER, pages_total INTEGER, pages_readable INTEGER,
        passages INTEGER, rules INTEGER, warnings TEXT NOT NULL DEFAULT '[]', error TEXT,
        created_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
        updated_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), started_at TEXT, finished_at TEXT)""",
    "CREATE INDEX IF NOT EXISTS idx_jobs_pack_digest ON ingest_jobs(pack_id, digest)",
    """CREATE TABLE IF NOT EXISTS tender_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pack_id TEXT NOT NULL REFERENCES packs(id) ON DELETE CASCADE,
        document_id TEXT NOT NULL, chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, tender_id TEXT, clause TEXT, target_clause TEXT, criterion TEXT,
        value_inr REAL, value_display TEXT, comparator TEXT,
        lots TEXT NOT NULL DEFAULT '[]', categories TEXT NOT NULL DEFAULT '[]',
        effective_date TEXT, term TEXT, aliases TEXT NOT NULL DEFAULT '[]',
        quote TEXT NOT NULL, quote_start INTEGER NOT NULL, quote_end INTEGER NOT NULL,
        data TEXT NOT NULL DEFAULT '{}')""",
    "CREATE INDEX IF NOT EXISTS idx_rules_lookup ON tender_rules(pack_id, tender_id, criterion, kind)",
    "CREATE INDEX IF NOT EXISTS idx_rules_clause ON tender_rules(pack_id, tender_id, clause)",
    "CREATE INDEX IF NOT EXISTS idx_rules_chunk ON tender_rules(pack_id, chunk_id)",
    """CREATE TABLE IF NOT EXISTS tender_links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pack_id TEXT NOT NULL REFERENCES packs(id) ON DELETE CASCADE,
        source_rule_id INTEGER NOT NULL REFERENCES tender_rules(id) ON DELETE CASCADE,
        target_rule_id INTEGER NOT NULL REFERENCES tender_rules(id) ON DELETE CASCADE,
        source_chunk_id INTEGER NOT NULL, target_chunk_id INTEGER NOT NULL,
        relation TEXT NOT NULL, tender_id TEXT, clause TEXT,
        validation_state TEXT NOT NULL, reason TEXT, data TEXT NOT NULL DEFAULT '{}')""",
    "CREATE INDEX IF NOT EXISTS idx_links_source ON tender_links(pack_id, source_chunk_id)",
    "CREATE INDEX IF NOT EXISTS idx_links_target ON tender_links(pack_id, target_chunk_id)",
    "CREATE INDEX IF NOT EXISTS idx_links_rules ON tender_links(pack_id, source_rule_id, target_rule_id)",
]

V2_COLUMNS = {
    "documents": [("stored_path", "TEXT"), ("media_type", "TEXT"), ("size_bytes", "INTEGER"),
                  ("segmenter", "TEXT DEFAULT 'legacy_v1'")],
    "chunks": [("section", "TEXT"), ("clause", "TEXT"), ("char_start", "INTEGER"), ("char_end", "INTEGER")],
}
# Version 3: where a table-row passage came from (page, table, physical rows, columns, bbox), as JSON.
V3_COLUMNS = {"chunks": [("provenance", "TEXT")]}
# Version 4: OCR of identity pages (image, lines, readings and their checks), reviewer decisions on which tender a
# document belongs to, and the source an uploader states for a file (e.g. the issuer archive row it came from).
V4_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS ocr_pages (
        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, page_num INTEGER NOT NULL,
        engine TEXT NOT NULL, dpi INTEGER NOT NULL, image_path TEXT, text TEXT NOT NULL,
        lines TEXT NOT NULL DEFAULT '[]', fields TEXT NOT NULL DEFAULT '[]', role TEXT,
        created_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), PRIMARY KEY(document_id, page_num))""",
    """CREATE TABLE IF NOT EXISTS association_decisions (
        pack_id TEXT NOT NULL REFERENCES packs(id) ON DELETE CASCADE, document_id TEXT NOT NULL,
        tender_id TEXT NOT NULL, decision TEXT NOT NULL CHECK (decision IN ('confirm', 'reject')),
        reviewer TEXT, note TEXT, decided_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
        PRIMARY KEY(pack_id, document_id, tender_id))""",
]
V4_COLUMNS = {"ingest_jobs": [("source", "TEXT")], "pack_documents": [("source", "TEXT")]}
# v5: who made a decision (a human reviewer, or a simulation entered by an agent or test), the association evidence
# the reviewer saw, and an append-only log so that a decision that is changed later stays on record.
V5_COLUMNS = {"association_decisions": [("actor_kind", "TEXT NOT NULL DEFAULT 'human'"), ("evidence", "TEXT")]}
V5_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS association_decision_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, pack_id TEXT NOT NULL REFERENCES packs(id) ON DELETE CASCADE,
        document_id TEXT NOT NULL, tender_id TEXT NOT NULL,
        decision TEXT NOT NULL CHECK (decision IN ('confirm', 'reject', 'clear')),
        actor_kind TEXT NOT NULL CHECK (actor_kind IN ('human', 'simulation')), reviewer TEXT, note TEXT,
        previous TEXT, evidence TEXT, pack_revision_before INTEGER, rules_before INTEGER, rules_after INTEGER,
        decided_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))""",
]


def _loads(value, default):
    try:
        return json.loads(value) if value else default
    except (TypeError, ValueError):
        return default


def _membership_dict(row) -> dict:
    item = dict(row)
    item["warnings"] = _loads(item.get("warnings"), [])
    for key in ("issue_date_evidence", "effective_date_evidence"):
        if key in item:
            item[key] = _loads(item[key], None)
    if "meta" in item:
        item["meta"] = _loads(item["meta"], {})
    if "source" in item:
        item["source"] = _loads(item["source"], None)
    return item


def _ocr_dict(row) -> dict:
    item = dict(row)
    item["lines"] = _loads(item["lines"], [])
    item["fields"] = _loads(item["fields"], [])
    item["role"] = _loads(item["role"], None)
    return item


class Store:
    def __init__(self, db_path: str | Path):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    # ---- connections ---------------------------------------------------------------------------
    def connect(self):
        cx = sqlite3.connect(self.path, timeout=30)
        cx.row_factory = sqlite3.Row
        cx.execute("PRAGMA foreign_keys=ON")
        return cx

    @contextmanager
    def read(self):
        cx = self.connect()
        try:
            yield cx
        finally:
            cx.close()

    @contextmanager
    def tx(self, immediate: bool = True):
        """Explicit transaction; everything inside commits together or not at all."""
        cx = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        cx.row_factory = sqlite3.Row
        cx.execute("PRAGMA foreign_keys=ON")
        try:
            cx.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield cx
            cx.execute("COMMIT")
        except BaseException:
            if cx.in_transaction:
                cx.execute("ROLLBACK")
            raise
        finally:
            cx.close()

    # ---- migrations ----------------------------------------------------------------------------
    def schema_version(self) -> int:
        with self.read() as cx:
            return cx.execute("PRAGMA user_version").fetchone()[0]

    def initialize(self):
        with self.tx() as cx:
            version = cx.execute("PRAGMA user_version").fetchone()[0]
            if version < 1:
                for statement in V1_STATEMENTS:
                    cx.execute(statement)
                cx.execute("PRAGMA user_version=1")
            if version < 2:
                for statement in V2_STATEMENTS:
                    cx.execute(statement)
                for table, columns in V2_COLUMNS.items():
                    existing = {r[1] for r in cx.execute(f"PRAGMA table_info({table})")}
                    for name, decl in columns:
                        if name not in existing:
                            cx.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")
                # Legacy documents keep their IDs and join the default pack; originals were never stored.
                cx.execute("""INSERT OR IGNORE INTO pack_documents(pack_id, document_id, display_name,
                              extraction_state, warnings)
                              SELECT 'default', id, name, 'ready', ? FROM documents""",
                           (json.dumps([LEGACY_REUPLOAD_WARNING]),))
                cx.execute("UPDATE packs SET links_dirty=1 WHERE id='default'")
                cx.execute("PRAGMA user_version=2")
            if version < 3:
                for table, columns in V3_COLUMNS.items():
                    existing = {r[1] for r in cx.execute(f"PRAGMA table_info({table})")}
                    for name, decl in columns:
                        if name not in existing:
                            cx.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")
                cx.execute("PRAGMA user_version=3")
            if version < 4:
                for statement in V4_STATEMENTS:
                    cx.execute(statement)
                for table, columns in V4_COLUMNS.items():
                    existing = {r[1] for r in cx.execute(f"PRAGMA table_info({table})")}
                    for name, decl in columns:
                        if name not in existing:
                            cx.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")
                cx.execute("PRAGMA user_version=4")
            if version < 5:
                for table, columns in V5_COLUMNS.items():
                    existing = {r[1] for r in cx.execute(f"PRAGMA table_info({table})")}
                    for name, decl in columns:
                        if name not in existing:
                            cx.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")
                for statement in V5_STATEMENTS:
                    cx.execute(statement)
                cx.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

    # ---- packs ---------------------------------------------------------------------------------
    def create_pack(self, name: str, model_assist: bool = False) -> dict:
        pack_id = uuid4().hex[:12]
        with self.tx() as cx:
            cx.execute("INSERT INTO packs(id, name, model_assist, links_dirty) VALUES (?,?,?,0)",
                       (pack_id, name, int(model_assist)))
        return self.get_pack(pack_id)

    def get_pack(self, pack_id: str) -> dict | None:
        with self.read() as cx:
            row = cx.execute("""SELECT p.*, (SELECT COUNT(*) FROM pack_documents m WHERE m.pack_id=p.id
                                AND m.extraction_state IN ('ready','partial')) AS document_count
                                FROM packs p WHERE p.id=?""", (pack_id,)).fetchone()
        return dict(row) if row else None

    def packs(self) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("""SELECT p.*, (SELECT COUNT(*) FROM pack_documents m WHERE m.pack_id=p.id
                                 AND m.extraction_state IN ('ready','partial')) AS document_count
                                 FROM packs p ORDER BY p.is_default DESC, p.created_at, p.id""").fetchall()
        return [dict(r) for r in rows]

    def set_model_assist(self, pack_id: str, enabled: bool):
        with self.tx() as cx:
            cx.execute("UPDATE packs SET model_assist=? WHERE id=?", (int(enabled), pack_id))

    def packs_needing_relink(self, rules_version: int) -> list[str]:
        with self.read() as cx:
            return [r[0] for r in cx.execute(
                "SELECT id FROM packs WHERE links_dirty=1 OR rules_version<>?", (rules_version,))]

    # ---- memberships ---------------------------------------------------------------------------
    def pack_documents(self, pack_id: str) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("""SELECT m.*, d.page_count, d.media_type, d.sha256, d.segmenter,
                                 d.stored_path IS NOT NULL AS has_original,
                                 (SELECT COUNT(*) FROM chunks c WHERE c.document_id=d.id) AS passage_count,
                                 (SELECT group_concat(page_num) FROM pages g WHERE g.document_id=d.id
                                  AND g.status='unreadable') AS unreadable_pages
                                 FROM pack_documents m JOIN documents d ON d.id=m.document_id
                                 WHERE m.pack_id=? ORDER BY m.created_at, m.id""", (pack_id,)).fetchall()
        out = []
        for row in rows:
            item = _membership_dict(row)
            item["has_original"] = bool(item["has_original"])
            item["unreadable_pages"] = sorted(int(x) for x in (item["unreadable_pages"] or "").split(",") if x)
            out.append(item)
        return out

    def membership(self, pack_id: str, document_id: str) -> dict | None:
        with self.read() as cx:
            row = cx.execute("SELECT * FROM pack_documents WHERE pack_id=? AND document_id=?",
                             (pack_id, document_id)).fetchone()
        return _membership_dict(row) if row else None

    def document_file(self, pack_id: str, document_id: str) -> dict | None:
        """Original file location for a document that is a visible member of the pack."""
        with self.read() as cx:
            row = cx.execute("""SELECT d.id, d.stored_path, d.media_type, m.display_name FROM documents d
                                JOIN pack_documents m ON m.document_id=d.id AND m.pack_id=?
                                AND m.extraction_state IN ('ready','partial') WHERE d.id=?""",
                             (pack_id, document_id)).fetchone()
        return dict(row) if row else None

    def document_by_digest(self, digest: str) -> dict | None:
        with self.read() as cx:
            row = cx.execute("SELECT * FROM documents WHERE sha256=?", (digest,)).fetchone()
        return dict(row) if row else None

    def set_stored_file(self, document_id: str, stored_path: str, media_type: str, size: int):
        with self.tx() as cx:
            cx.execute("""UPDATE documents SET stored_path=?, media_type=?, size_bytes=? WHERE id=?""",
                       (stored_path, media_type, size, document_id))
            rows = cx.execute("SELECT id, warnings FROM pack_documents WHERE document_id=?", (document_id,))
            for row in rows.fetchall():
                warnings = [w for w in _loads(row["warnings"], []) if w != LEGACY_REUPLOAD_WARNING]
                cx.execute("UPDATE pack_documents SET warnings=? WHERE id=?", (json.dumps(warnings), row["id"]))

    # ---- ingestion jobs ------------------------------------------------------------------------
    def begin_upload(self, pack_id: str, digest: str, filename: str, size: int, source: dict | None = None) -> dict:
        """Deduplicate before any expensive work. Serialized by an immediate transaction."""
        with self.tx() as cx:
            doc = cx.execute("SELECT id FROM documents WHERE sha256=?", (digest,)).fetchone()
            if doc:
                member = cx.execute("SELECT * FROM pack_documents WHERE pack_id=? AND document_id=?",
                                    (pack_id, doc["id"])).fetchone()
                if member and member["extraction_state"] in VISIBLE_STATES:
                    return {"duplicate": True, "membership": _membership_dict(member), "job": None}
            active = cx.execute(f"""SELECT * FROM ingest_jobs WHERE pack_id=? AND digest=?
                                    AND state IN {ACTIVE_JOB_STATES} ORDER BY created_at LIMIT 1""",
                                (pack_id, digest)).fetchone()
            if active:
                return {"duplicate": True, "membership": None, "job": self._job_dict(active)}
            job_id = uuid4().hex
            cx.execute("""INSERT INTO ingest_jobs(id, pack_id, digest, filename, state, size_bytes, source)
                          VALUES (?,?,?,?,'queued',?,?)""", (job_id, pack_id, digest, filename, size,
                                                           json.dumps(source) if source else None))
            row = cx.execute("SELECT * FROM ingest_jobs WHERE id=?", (job_id,)).fetchone()
            return {"duplicate": False, "membership": None, "job": self._job_dict(row)}

    @staticmethod
    def _job_dict(row) -> dict:
        item = dict(row)
        item["warnings"] = _loads(item.get("warnings"), [])
        return item

    def job(self, pack_id: str, job_id: str) -> dict | None:
        with self.read() as cx:
            row = cx.execute("SELECT * FROM ingest_jobs WHERE pack_id=? AND id=?", (pack_id, job_id)).fetchone()
        return self._job_dict(row) if row else None

    def jobs(self, pack_id: str, limit: int = 200) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("SELECT * FROM ingest_jobs WHERE pack_id=? ORDER BY created_at DESC LIMIT ?",
                              (pack_id, limit)).fetchall()
        return [self._job_dict(r) for r in rows]

    def active_job_count(self) -> int:
        with self.read() as cx:
            return cx.execute(f"SELECT COUNT(*) FROM ingest_jobs WHERE state IN {ACTIVE_JOB_STATES}").fetchone()[0]

    def update_job(self, job_id: str, cx=None, **fields):
        if "warnings" in fields:
            fields["warnings"] = json.dumps(fields["warnings"])
        assignments = ", ".join(f"{k}=?" for k in fields)
        sql = (f"UPDATE ingest_jobs SET {assignments}, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') "
               "WHERE id=?")
        if cx is not None:
            cx.execute(sql, (*fields.values(), job_id))
            return
        with self.tx() as own:
            own.execute(sql, (*fields.values(), job_id))

    def claim_job(self, job_id: str) -> dict | None:
        """Move a queued job to processing exactly once."""
        with self.tx() as cx:
            row = cx.execute("SELECT * FROM ingest_jobs WHERE id=? AND state='queued'", (job_id,)).fetchone()
            if not row:
                return None
            cx.execute("""UPDATE ingest_jobs SET state='processing', attempts=attempts+1,
                          started_at=strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                          updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""", (job_id,))
            return self._job_dict(row)

    def requeue_job(self, pack_id: str, job_id: str) -> dict | None:
        with self.tx() as cx:
            row = cx.execute("""SELECT * FROM ingest_jobs WHERE pack_id=? AND id=?
                                AND state IN ('interrupted','failed')""", (pack_id, job_id)).fetchone()
            if not row:
                return None
            cx.execute("""UPDATE ingest_jobs SET state='queued', error=NULL, finished_at=NULL,
                          updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""", (job_id,))
        return self.job(pack_id, job_id)

    def interrupt_stale_jobs(self) -> int:
        """Called on startup: work that was queued or running when the process stopped is retryable."""
        with self.tx() as cx:
            cur = cx.execute(f"""UPDATE ingest_jobs SET state='interrupted',
                                 error='Processing was interrupted by a server restart; retry to resume.',
                                 updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
                                 WHERE state IN {ACTIVE_JOB_STATES}""")
            return cur.rowcount

    # ---- publishing (atomic) -------------------------------------------------------------------
    def publish(self, *, pack_id: str, digest: str, display_name: str, parsed=None, passages=None,
                stored_path: str | None, media_type: str | None, size: int | None, warnings: list[str],
                legacy_chunks=None, job_id: str | None = None, relink=None, job_fields=None,
                partial: bool = False, ocr_pages: list[dict] | None = None, source: dict | None = None) -> dict:
        """Insert document text (if new), pack membership and derived rules in ONE transaction.

        Nothing becomes visible until the commit, so a crash leaves no partial index behind.
        ``legacy_chunks`` is the starter format: list per page of [(chunk_text, [Fact])].
        """
        with self.tx() as cx:
            row = cx.execute("SELECT id, stored_path FROM documents WHERE sha256=?", (digest,)).fetchone()
            created = row is None
            if row:
                doc_id = row["id"]
                if stored_path and not row["stored_path"]:
                    cx.execute("UPDATE documents SET stored_path=?, media_type=?, size_bytes=? WHERE id=?",
                               (stored_path, media_type, size, doc_id))
            else:
                doc_id = str(uuid4())
                segmenter = "legacy_v1" if legacy_chunks is not None else "passage_v1"
                page_count = len(legacy_chunks) if legacy_chunks is not None else len(parsed.pages)
                cx.execute("""INSERT INTO documents(id, name, sha256, page_count, stored_path, media_type,
                              size_bytes, segmenter) VALUES (?,?,?,?,?,?,?,?)""",
                           (doc_id, display_name, digest, page_count, stored_path, media_type, size, segmenter))
                if parsed is not None:
                    cx.executemany("INSERT INTO pages(document_id, page_num, text, status) VALUES (?,?,?,?)",
                                   [(doc_id, p.number, p.text, p.status) for p in parsed.pages])
                if legacy_chunks is not None:
                    page_texts = {p.number: p.text for p in parsed.pages} if parsed is not None else {}
                    for page_num, chunks in enumerate(legacy_chunks, start=1):
                        page_text = page_texts.get(page_num, "")
                        for content, facts in chunks:
                            start = page_text.find(content) if page_text else -1
                            cur = cx.execute("""INSERT INTO chunks(document_id, page_num, content, char_start,
                                                char_end) VALUES (?,?,?,?,?)""",
                                             (doc_id, page_num, content, start if start >= 0 else None,
                                              start + len(content) if start >= 0 else None))
                            cx.execute("INSERT INTO chunks_fts(content, chunk_id) VALUES (?,?)",
                                       (content, cur.lastrowid))
                            self._insert_facts(cx, cur.lastrowid, facts)
                else:
                    for p in passages:
                        cur = cx.execute("""INSERT INTO chunks(document_id, page_num, content, section, clause,
                                            char_start, char_end, provenance) VALUES (?,?,?,?,?,?,?,?)""",
                                         (doc_id, p.page, p.text, p.section, p.clause, p.start, p.end,
                                          json.dumps(p.provenance) if p.provenance else None))
                        cx.execute("INSERT INTO chunks_fts(content, chunk_id) VALUES (?,?)", (p.text, cur.lastrowid))
            for page in ocr_pages or []:  # identity OCR is stored per document, like its passages
                cx.execute("""INSERT OR REPLACE INTO ocr_pages(document_id, page_num, engine, dpi, image_path, text,
                              lines, fields, role) VALUES (?,?,?,?,?,?,?,?,?)""",
                           (doc_id, page["page"], page["engine"], page["dpi"], page.get("image"), page["text"],
                            json.dumps(page["lines"]), json.dumps(page["fields"]),
                            json.dumps(page["role"]) if page.get("role") else None))
            state = "partial" if partial or (parsed is not None and parsed.unreadable_pages) else "ready"
            member = cx.execute("SELECT id FROM pack_documents WHERE pack_id=? AND document_id=?",
                                (pack_id, doc_id)).fetchone()
            if member:
                cx.execute("""UPDATE pack_documents SET extraction_state=?, warnings=?, version=version+1,
                              source=COALESCE(?, source) WHERE id=?""",
                           (state, json.dumps(warnings), json.dumps(source) if source else None, member["id"]))
            else:
                cx.execute("""INSERT INTO pack_documents(pack_id, document_id, display_name, extraction_state,
                              warnings, source) VALUES (?,?,?,?,?,?)""",
                           (pack_id, doc_id, display_name, state, json.dumps(warnings),
                            json.dumps(source) if source else None))
            cx.execute("UPDATE packs SET links_dirty=1 WHERE id=?", (pack_id,))
            rule_count = relink(cx, pack_id) if relink else None
            if job_id:
                fields = dict(job_fields or {})
                fields.update(state=state, document_id=doc_id, warnings=warnings, error=None,
                              finished_at=_now_sql(cx))
                if rule_count is not None:
                    fields["rules"] = rule_count
                self.update_job(job_id, cx=cx, **fields)
            return {"document_id": doc_id, "state": state, "created": created}

    @staticmethod
    def _insert_facts(cx, chunk_id, facts):
        for fact in facts:
            cx.execute("""INSERT INTO facts(chunk_id,subject,predicate,object,subject_key,object_key,evidence)
                          VALUES(?,?,?,?,?,?,?)""",
                       (chunk_id, fact.subject, fact.predicate, fact.object,
                        canon(fact.subject), canon(fact.object), fact.evidence))

    def unreadable_pages(self, document_id: str) -> list[int]:
        with self.read() as cx:
            return [r[0] for r in cx.execute("SELECT page_num FROM pages WHERE document_id=? AND status='unreadable' "
                                             "ORDER BY page_num", (document_id,))]

    def document_chunks(self, document_id: str) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("SELECT id, page_num, content FROM chunks WHERE document_id=? ORDER BY id",
                              (document_id,)).fetchall()
        return [dict(r) for r in rows]

    def add_missing_facts(self, document_id: str, chunk_facts: dict[int, list]):
        with self.tx() as cx:
            for chunk_id, facts in chunk_facts.items():
                if not cx.execute("SELECT 1 FROM facts WHERE chunk_id=? LIMIT 1", (chunk_id,)).fetchone():
                    self._insert_facts(cx, chunk_id, facts)

    # ---- derived tender rules and links --------------------------------------------------------
    def pack_corpus(self, cx, pack_id: str) -> list[dict]:
        """All passages of visible pack documents, in reading order, for (re)deriving rules."""
        rows = cx.execute("""SELECT c.id AS chunk_id, c.document_id, c.page_num, c.content, c.clause, c.section,
                             c.provenance, m.display_name, m.created_at AS member_created
                             FROM chunks c JOIN pack_documents m ON m.document_id=c.document_id AND m.pack_id=?
                             AND m.extraction_state IN ('ready','partial')
                             ORDER BY m.id, c.page_num, COALESCE(c.char_start, 0), c.id""", (pack_id,)).fetchall()
        return [{**dict(r), "provenance": _loads(r["provenance"], None)} for r in rows]

    def pack_identity_inputs(self, cx, pack_id: str) -> dict[str, dict]:
        """Per visible document: display name, uploader-stated source and identity OCR pages."""
        docs = {r["document_id"]: {"display_name": r["display_name"], "source": _loads(r["source"], None), "ocr": []}
                for r in cx.execute("""SELECT document_id, display_name, source FROM pack_documents WHERE pack_id=?
                                       AND extraction_state IN ('ready','partial') ORDER BY id""", (pack_id,))}
        if docs:
            marks = ",".join("?" for _ in docs)
            for r in cx.execute(f"""SELECT * FROM ocr_pages WHERE document_id IN ({marks})
                                    ORDER BY document_id, page_num""", tuple(docs)):
                docs[r["document_id"]]["ocr"].append(_ocr_dict(r))
        return docs

    def association_decisions(self, cx, pack_id: str) -> list[dict]:
        return [dict(r) for r in cx.execute("""SELECT * FROM association_decisions WHERE pack_id=?
                                               ORDER BY decided_at""", (pack_id,))]

    def decide_association(self, pack_id: str, document_id: str, tender_id: str, decision: str | None,
                           reviewer: str | None, note: str | None, relink, actor_kind: str = "human",
                           evidence: dict | None = None) -> dict:
        """Record (or clear, with decision None) a confirmation or rejection, then re-derive the whole pack.

        Re-deriving replaces every rule and link of the pack and bumps its revision, so rules that followed from an
        earlier decision disappear with it and cached contexts (and the answers built from them) are invalidated.
        Every change is appended to association_decision_log with the evidence shown at the time."""
        with self.tx() as cx:
            prev = cx.execute("""SELECT decision, actor_kind, reviewer, decided_at FROM association_decisions
                                 WHERE pack_id=? AND document_id=? AND tender_id=?""",
                              (pack_id, document_id, tender_id)).fetchone()
            revision = cx.execute("SELECT revision FROM packs WHERE id=?", (pack_id,)).fetchone()[0]
            rules_before = cx.execute("SELECT COUNT(*) FROM tender_rules WHERE pack_id=?", (pack_id,)).fetchone()[0]
            cx.execute("DELETE FROM association_decisions WHERE pack_id=? AND document_id=? AND tender_id=?",
                       (pack_id, document_id, tender_id))
            if decision:
                cx.execute("""INSERT INTO association_decisions(pack_id, document_id, tender_id, decision, reviewer,
                              note, actor_kind, evidence) VALUES (?,?,?,?,?,?,?,?)""",
                           (pack_id, document_id, tender_id, decision, reviewer, note, actor_kind,
                            json.dumps(evidence) if evidence is not None else None))
            cx.execute("UPDATE packs SET links_dirty=1 WHERE id=?", (pack_id,))
            rules_after = relink(cx, pack_id)
            cx.execute("""INSERT INTO association_decision_log(pack_id, document_id, tender_id, decision, actor_kind,
                          reviewer, note, previous, evidence, pack_revision_before, rules_before, rules_after)
                          VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (pack_id, document_id, tender_id, decision or "clear", actor_kind, reviewer, note,
                        json.dumps(dict(prev)) if prev else None,
                        json.dumps(evidence) if evidence is not None else None, revision, rules_before, rules_after))
            return {"previous": dict(prev) if prev else None, "rules_before": rules_before, "rules_after": rules_after,
                    "revision_before": revision}

    def association_log(self, pack_id: str) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("SELECT * FROM association_decision_log WHERE pack_id=? ORDER BY id", (pack_id,))
            return [{**dict(r), "previous": _loads(r["previous"], None), "evidence": _loads(r["evidence"], None)}
                    for r in rows]

    def document_ocr(self, pack_id: str, document_id: str) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("""SELECT o.* FROM ocr_pages o JOIN pack_documents m ON m.document_id=o.document_id
                                 AND m.pack_id=? WHERE o.document_id=? ORDER BY o.page_num""",
                              (pack_id, document_id)).fetchall()
        return [_ocr_dict(r) for r in rows]

    def replace_derived(self, cx, pack_id: str, doc_meta: dict[str, dict], rules: list[dict],
                        links: list[dict], rules_version: int) -> int:
        cx.execute("DELETE FROM tender_links WHERE pack_id=?", (pack_id,))
        cx.execute("DELETE FROM tender_rules WHERE pack_id=?", (pack_id,))
        for doc_id, meta in doc_meta.items():
            cx.execute("""UPDATE pack_documents SET tender_id=?, doc_role=?, issuer=?, amendment_no=?, issue_date=?,
                          issue_date_evidence=?, effective_date=?, effective_date_evidence=?, meta=?
                          WHERE pack_id=? AND document_id=?""",
                       (meta.get("tender_id"), meta.get("role"), meta.get("issuer"), meta.get("amendment_no"),
                        meta.get("issue_date"), json.dumps(meta.get("issue_date_evidence")),
                        meta.get("effective_date"), json.dumps(meta.get("effective_date_evidence")),
                        json.dumps(meta), pack_id, doc_id))
        id_map = {}
        for rule in rules:
            cur = cx.execute("""INSERT INTO tender_rules(pack_id, document_id, chunk_id, kind, tender_id, clause,
                                target_clause, criterion, value_inr, value_display, comparator, lots, categories,
                                effective_date, term, aliases, quote, quote_start, quote_end, data)
                                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                             (pack_id, rule["document_id"], rule["chunk_id"], rule["kind"], rule.get("tender_id"),
                              rule.get("clause"), rule.get("target_clause"), rule.get("criterion"),
                              rule.get("value_inr"), rule.get("value_display"), rule.get("comparator"),
                              json.dumps(rule.get("lots") or []), json.dumps(rule.get("categories") or []),
                              rule.get("effective_date"), rule.get("term"), json.dumps(rule.get("aliases") or []),
                              rule["quote"], rule["quote_start"], rule["quote_end"],
                              json.dumps(rule.get("data") or {})))
            id_map[rule["key"]] = cur.lastrowid
        for link in links:
            cx.execute("""INSERT INTO tender_links(pack_id, source_rule_id, target_rule_id, source_chunk_id,
                          target_chunk_id, relation, tender_id, clause, validation_state, reason, data)
                          VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                       (pack_id, id_map[link["source"]], id_map[link["target"]], link["source_chunk_id"],
                        link["target_chunk_id"], link["relation"], link.get("tender_id"), link.get("clause"),
                        link["validation_state"], link.get("reason"), json.dumps(link.get("data") or {})))
        cx.execute("UPDATE packs SET links_dirty=0, rules_version=?, revision=revision+1 WHERE id=?",
                   (rules_version, pack_id))
        return len(rules)

    def pack_rules(self, pack_id: str) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("""SELECT r.*, c.page_num, c.content AS passage, m.display_name
                                 FROM tender_rules r JOIN chunks c ON c.id=r.chunk_id
                                 JOIN pack_documents m ON m.document_id=r.document_id AND m.pack_id=r.pack_id
                                 WHERE r.pack_id=? ORDER BY r.id""", (pack_id,)).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            for key in ("lots", "categories", "aliases"):
                item[key] = _loads(item[key], [])
            item["data"] = _loads(item["data"], {})
            out.append(item)
        return out

    def pack_links(self, pack_id: str) -> list[dict]:
        with self.read() as cx:
            rows = cx.execute("SELECT * FROM tender_links WHERE pack_id=? ORDER BY id", (pack_id,)).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["data"] = _loads(item["data"], {})
            out.append(item)
        return out

    # ---- pack-scoped retrieval -----------------------------------------------------------------
    @staticmethod
    def _fts_query(text: str) -> str | None:
        tokens = list(dict.fromkeys(re.findall(r"\w{3,}", canon(text))))[:24]
        return " OR ".join('"' + t.replace('"', '') + '"' for t in tokens) if tokens else None

    def search_pack(self, pack_id: str, query: str, limit: int = 10) -> list[dict]:
        fts_query = self._fts_query(query)
        if not fts_query:
            return []
        with self.read() as cx:
            rows = cx.execute("""SELECT c.id, c.document_id, m.display_name AS name, c.page_num, c.content,
                c.clause, c.section, bm25(chunks_fts) AS score FROM chunks_fts
                JOIN chunks c ON c.id=chunks_fts.chunk_id
                JOIN pack_documents m ON m.document_id=c.document_id AND m.pack_id=?
                     AND m.extraction_state IN ('ready','partial')
                WHERE chunks_fts MATCH ? ORDER BY score ASC, c.id ASC LIMIT ?""",
                              (pack_id, fts_query, limit)).fetchall()
        return [dict(x) for x in rows]

    def pack_chunks(self, pack_id: str, chunk_ids: list[int]) -> dict[int, dict]:
        """Passages by ID, restricted to visible members of the pack (cross-pack IDs are simply absent)."""
        unique = list(dict.fromkeys(int(x) for x in chunk_ids))
        if not unique:
            return {}
        out = {}
        with self.read() as cx:
            for start in range(0, len(unique), 500):
                part = unique[start:start + 500]
                marks = ",".join("?" for _ in part)
                rows = cx.execute(f"""SELECT c.id, c.document_id, c.page_num, c.content, c.clause, c.section,
                    c.char_start, c.char_end, c.provenance, m.display_name AS name, m.tender_id, m.doc_role,
                    d.stored_path IS NOT NULL AS has_original, d.media_type
                    FROM chunks c JOIN pack_documents m ON m.document_id=c.document_id AND m.pack_id=?
                         AND m.extraction_state IN ('ready','partial')
                    JOIN documents d ON d.id=c.document_id WHERE c.id IN ({marks})""", (pack_id, *part)).fetchall()
                for row in rows:
                    item = dict(row)
                    item["has_original"] = bool(item["has_original"])
                    item["provenance"] = _loads(item["provenance"], None)
                    out[item["id"]] = item
        return out

    def page_text(self, pack_id: str, document_id: str, page_num: int) -> dict | None:
        with self.read() as cx:
            row = cx.execute("""SELECT g.text, g.status FROM pages g JOIN pack_documents m
                                ON m.document_id=g.document_id AND m.pack_id=? AND m.extraction_state IN
                                ('ready','partial') WHERE g.document_id=? AND g.page_num=?""",
                             (pack_id, document_id, page_num)).fetchone()
        return dict(row) if row else None

    # ---- legacy API (default pack only) --------------------------------------------------------
    def insert_document(self, name: str, digest: str, pages: list[list[tuple[str, list]]]) -> tuple[str, bool]:
        """Starter-compatible insert into the default pack (no original file stored)."""
        existing = self.document_by_digest(digest)
        if existing and self.membership(DEFAULT_PACK, existing["id"]):
            return existing["id"], True
        result = self.publish(pack_id=DEFAULT_PACK, digest=digest, display_name=name, legacy_chunks=pages,
                              stored_path=None, media_type=None, size=None, warnings=[LEGACY_REUPLOAD_WARNING])
        return result["document_id"], False

    def documents(self):
        with self.read() as cx:
            return [dict(x) for x in cx.execute("""SELECT d.id, m.display_name AS name, d.page_count,
                    d.created_at FROM pack_documents m JOIN documents d ON d.id=m.document_id
                    WHERE m.pack_id=? AND m.extraction_state IN ('ready','partial')
                    ORDER BY m.created_at DESC, m.id DESC""", (DEFAULT_PACK,))]

    def search(self, question: str, limit: int = 12):
        return [{k: x[k] for k in ("id", "document_id", "name", "page_num", "content", "score")}
                for x in self.search_pack(DEFAULT_PACK, question, limit)]

    _FACT_SELECT = """SELECT f.id, f.chunk_id, f.subject, f.predicate, f.object, f.subject_key, f.object_key,
        f.evidence, c.document_id, c.page_num, m.display_name AS name FROM facts f
        JOIN chunks c ON c.id=f.chunk_id
        JOIN pack_documents m ON m.document_id=c.document_id AND m.pack_id=?
             AND m.extraction_state IN ('ready','partial')"""

    def graph(self, max_edges: int = 500, pack_id: str = DEFAULT_PACK):
        with self.read() as cx:
            rows = cx.execute(self._FACT_SELECT + " ORDER BY f.id LIMIT ?", (pack_id, max_edges)).fetchall()
        edges = [dict(x) for x in rows]
        node_docs: dict[str, set[str]] = {}
        names = {}
        for e in edges:
            for key, label in ((e["subject_key"], e["subject"]), (e["object_key"], e["object"])):
                node_docs.setdefault(key, set()).add(e["document_id"])
                names.setdefault(key, label)
        nodes = [{"id": k, "label": names[k], "document_count": len(ds),
                  "cross_document": len(ds) > 1} for k, ds in node_docs.items()]
        shared = [x for x in nodes if x["cross_document"]]
        return {"nodes": nodes, "edges": edges, "shared_entities": shared}

    def expand(self, question: str, seed_chunk_ids: list[int], max_hops: int = 2, max_facts: int = 24,
               fanout: int = 40, pack_id: str = DEFAULT_PACK):
        """Breadth-first expansion over canonical entity keys using indexed, pack-scoped neighbor queries.

        Legacy relations stay undirected for connectivity; predicates keep their direction in output.
        """
        words = canon(question).split()
        grams = {" ".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, min(len(words), i + 6) + 1)}
        grams = [g for g in grams if len(g) >= 3]
        included: dict[int, dict] = {}
        with self.read() as cx:
            seeds: set[str] = set()
            if seed_chunk_ids:
                ids = list(dict.fromkeys(seed_chunk_ids))[:40]
                marks = ",".join("?" for _ in ids)
                for row in cx.execute(self._FACT_SELECT + f" WHERE f.chunk_id IN ({marks})", (pack_id, *ids)):
                    seeds.update((row["subject_key"], row["object_key"]))
            for start in range(0, len(grams), 200):
                part = grams[start:start + 200]
                marks = ",".join("?" for _ in part)
                for row in cx.execute(self._FACT_SELECT + f" WHERE f.subject_key IN ({marks}) "
                                      f"OR f.object_key IN ({marks})", (pack_id, *part, *part)):
                    for key in (row["subject_key"], row["object_key"]):
                        if key in part:
                            seeds.add(key)
            visited = set(seeds)
            frontier = sorted(seeds)
            depth = 0
            while frontier and depth < max_hops and len(included) < max_facts:
                next_frontier = []
                for node in frontier:
                    rows = cx.execute(self._FACT_SELECT + " WHERE f.subject_key=? OR f.object_key=? "
                                      "ORDER BY f.id LIMIT ?", (pack_id, node, node, fanout)).fetchall()
                    for row in rows:
                        edge = dict(row)
                        included.setdefault(edge["id"], edge)
                        other = edge["object_key"] if edge["subject_key"] == node else edge["subject_key"]
                        if other not in visited:
                            visited.add(other)
                            next_frontier.append(other)
                        if len(included) >= max_facts:
                            break
                    if len(included) >= max_facts:
                        break
                frontier = next_frontier
                depth += 1
        return list(included.values())

    def cited_chunks(self, chunk_ids: list[int], pack_id: str = DEFAULT_PACK):
        unique = list(dict.fromkeys(chunk_ids))[:40]
        found = self.pack_chunks(pack_id, unique)
        return [found[i] for i in unique if i in found]


def _now_sql(cx) -> str:
    return cx.execute("SELECT strftime('%Y-%m-%dT%H:%M:%fZ','now')").fetchone()[0]
