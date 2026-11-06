"""Frozen copy of the Day-1 starter Store (schema v0), used only to build pre-migration test databases."""
"""SQLite-backed source/provenance graph and FTS5 retrieval for the initial MVP."""
import re
import sqlite3
import unicodedata
from collections import defaultdict, deque
from pathlib import Path
from uuid import uuid4


def canon(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"[^\w]+", " ", text, flags=re.UNICODE).strip()


class Store:
    def __init__(self, db_path: str | Path):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        cx = sqlite3.connect(self.path, timeout=30)
        cx.row_factory = sqlite3.Row
        cx.execute("PRAGMA foreign_keys=ON")
        return cx

    def initialize(self):
        with self.connect() as cx:
            cx.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL,
                page_count INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                page_num INTEGER NOT NULL, content TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(content, chunk_id UNINDEXED, tokenize='unicode61');
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
                subject TEXT NOT NULL, predicate TEXT NOT NULL, object TEXT NOT NULL,
                subject_key TEXT NOT NULL, object_key TEXT NOT NULL,
                evidence TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_facts_subject ON facts(subject_key);
            CREATE INDEX IF NOT EXISTS idx_facts_object ON facts(object_key);
            """)

    def insert_document(self, name: str, digest: str, pages: list[list[tuple[str, list]]]) -> tuple[str, bool]:
        # pages: list of [(chunk_text, [Fact,...])]
        with self.connect() as cx:
            existing = cx.execute("SELECT id FROM documents WHERE sha256=?", (digest,)).fetchone()
            if existing:
                return existing["id"], True
            doc_id = str(uuid4())
            cx.execute("INSERT INTO documents(id,name,sha256,page_count) VALUES(?,?,?,?)",
                       (doc_id, name, digest, len(pages)))
            for page_num, chunks in enumerate(pages, start=1):
                for content, facts in chunks:
                    cur = cx.execute("INSERT INTO chunks(document_id,page_num,content) VALUES(?,?,?)",
                                     (doc_id, page_num, content))
                    chunk_id = cur.lastrowid
                    cx.execute("INSERT INTO chunks_fts(content,chunk_id) VALUES (?,?)", (content, chunk_id))
                    for fact in facts:
                        cx.execute("""INSERT INTO facts(chunk_id,subject,predicate,object,subject_key,object_key,evidence)
                                      VALUES(?,?,?,?,?,?,?)""",
                                   (chunk_id, fact.subject, fact.predicate, fact.object,
                                    canon(fact.subject), canon(fact.object), fact.evidence))
            return doc_id, False

    def documents(self):
        with self.connect() as cx:
            return [dict(x) for x in cx.execute("SELECT id,name,page_count,created_at FROM documents ORDER BY created_at DESC,id DESC")]

    def search(self, question: str, limit: int = 12):
        tokens = list(dict.fromkeys(re.findall(r"\w{3,}", canon(question))))[:20]
        if not tokens:
            return []
        fts_query = " OR ".join('"'+t.replace('"', '')+'"' for t in tokens)
        with self.connect() as cx:
            rows = cx.execute("""SELECT c.id,c.document_id,d.name,c.page_num,c.content,
                bm25(chunks_fts) AS score FROM chunks_fts
                JOIN chunks c ON c.id=chunks_fts.chunk_id
                JOIN documents d ON d.id=c.document_id
                WHERE chunks_fts MATCH ? ORDER BY score ASC LIMIT ?""", (fts_query, limit)).fetchall()
        return [dict(x) for x in rows]

    def graph(self, max_edges: int = 500):
        with self.connect() as cx:
            rows = cx.execute("""SELECT f.id,f.chunk_id,f.subject,f.predicate,f.object,
                f.subject_key,f.object_key,f.evidence,c.document_id,c.page_num,d.name
                FROM facts f JOIN chunks c ON c.id=f.chunk_id
                JOIN documents d ON d.id=c.document_id ORDER BY f.id LIMIT ?""", (max_edges,)).fetchall()
        edges = [dict(x) for x in rows]
        node_docs: dict[str, set[str]] = defaultdict(set)
        names = {}
        for e in edges:
            for key, label in ((e["subject_key"], e["subject"]), (e["object_key"], e["object"])):
                node_docs[key].add(e["document_id"])
                names.setdefault(key, label)
        nodes = [{"id": k, "label": names[k], "document_count": len(ds),
                  "cross_document": len(ds) > 1} for k, ds in node_docs.items()]
        shared = [x for x in nodes if x["cross_document"]]
        return {"nodes": nodes, "edges": edges, "shared_entities": shared}

    def expand(self, question: str, seed_chunk_ids: list[int], max_hops: int = 2, max_facts: int = 24):
        # For MVP, relations are undirected for connectivity; predicates preserve direction in output.
        graph = self.graph(max_edges=20000)
        edges = graph["edges"]
        if not edges:
            return []
        adjacency: dict[str, list[dict]] = defaultdict(list)
        seeds = set()
        q = " " + canon(question) + " "
        for edge in edges:
            adjacency[edge["subject_key"]].append(edge)
            adjacency[edge["object_key"]].append(edge)
            if edge["chunk_id"] in seed_chunk_ids:
                seeds.add(edge["subject_key"])
                seeds.add(edge["object_key"])
            for key in (edge["subject_key"], edge["object_key"]):
                if key and len(key) >= 3 and " " + key + " " in q:
                    seeds.add(key)
        # Do not walk the entire graph if no matching lexical seed exists.
        visited = set(seeds)
        queue = deque((key, 0) for key in sorted(seeds))
        included = {}
        while queue and len(included) < max_facts:
            node, depth = queue.popleft()
            if depth >= max_hops:
                continue
            for edge in adjacency.get(node, []):
                included.setdefault(edge["id"], edge)
                other = edge["object_key"] if edge["subject_key"] == node else edge["subject_key"]
                if other not in visited:
                    visited.add(other)
                    queue.append((other, depth + 1))
                if len(included) >= max_facts:
                    break
        return list(included.values())

    def cited_chunks(self, chunk_ids: list[int]):
        if not chunk_ids:
            return []
        unique = list(dict.fromkeys(chunk_ids))[:40]
        placeholders = ",".join("?" for _ in unique)
        with self.connect() as cx:
            rows = cx.execute(f"""SELECT c.id,c.document_id,c.page_num,c.content,d.name FROM chunks c
                 JOIN documents d ON d.id=c.document_id WHERE c.id IN ({placeholders})""", unique).fetchall()
        mapped = {x["id"]: dict(x) for x in rows}
        return [mapped[id_] for id_ in unique if id_ in mapped]
