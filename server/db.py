"""
SQLite 데이터베이스 관리 모듈
"""
import sqlite3
import os
import json
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", "./data/app.db")
# 실행 위치(cwd)와 무관하게 레포 루트 기준으로 DB 경로를 고정한다.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
db_path = Path(DB_PATH) if os.path.isabs(DB_PATH) else (PROJECT_ROOT / DB_PATH)
db_path.parent.mkdir(parents=True, exist_ok=True)


class Database:
    def __init__(self, db_file=str(db_path)):
        self.db_file = db_file
        self.init_db()

    @contextmanager
    def get_connection(self):
        """데이터베이스 연결을 반환하는 컨텍스트 매니저"""
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def init_db(self):
        """데이터베이스 스키마 초기화"""
        with self.get_connection() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reporter_text TEXT,
                    address TEXT,
                    status TEXT NOT NULL DEFAULT 'RECEIVED',
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
                );

                CREATE TABLE IF NOT EXISTS extracted_entities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    entity_key TEXT NOT NULL,
                    entity_value TEXT,
                    confidence REAL,
                    source TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS can_cards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    conditions_json TEXT NOT NULL,
                    actions_json TEXT NOT NULL,
                    needs_json TEXT NOT NULL,
                    sop_json TEXT,
                    priority TEXT,
                    risk_score INTEGER,
                    rationale TEXT,
                    llm_used INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS analysis_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    stage TEXT NOT NULL,
                    input_json TEXT,
                    output_json TEXT,
                    latency_ms INTEGER,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS stt_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    seq INTEGER NOT NULL,
                    transcript_text TEXT,
                    is_final INTEGER NOT NULL DEFAULT 0,
                    source TEXT NOT NULL DEFAULT 'stt_service',
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS incident_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    original_name TEXT NOT NULL,
                    stored_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    mime_type TEXT,
                    file_size INTEGER,
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS ml_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    request_json TEXT,
                    response_json TEXT,
                    status TEXT NOT NULL DEFAULT 'RECEIVED',
                    error_message TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
                );
            """)

    def insert_incident(self, reporter_text=None, address=None, status="RECEIVED"):
        """신고 사건 생성"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO incidents (reporter_text, address, status)
                   VALUES (?, ?, ?)""",
                (reporter_text, address, status)
            )
            return cursor.lastrowid

    def get_incident(self, incident_id):
        """신고 사건 조회"""
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM incidents WHERE id = ?",
                (incident_id,)
            ).fetchone()
            return dict(row) if row else None

    def update_incident_status(self, incident_id, status):
        """신고 상태 업데이트"""
        with self.get_connection() as conn:
            conn.execute(
                """UPDATE incidents 
                   SET status = ?, updated_at = datetime('now', 'localtime')
                   WHERE id = ?""",
                (status, incident_id)
            )

    def update_incident_transcript(self, incident_id, reporter_text):
        """신고 텍스트 업데이트"""
        with self.get_connection() as conn:
            conn.execute(
                """UPDATE incidents 
                   SET reporter_text = ?, updated_at = datetime('now', 'localtime')
                   WHERE id = ?""",
                (reporter_text, incident_id)
            )

    def insert_stt_chunk(self, incident_id, seq, transcript_text, is_final=False, source="stt_service"):
        """STT 청크 저장"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO stt_chunks (incident_id, seq, transcript_text, is_final, source)
                   VALUES (?, ?, ?, ?, ?)""",
                (incident_id, seq, transcript_text, 1 if is_final else 0, source)
            )
            return cursor.lastrowid

    def get_stt_chunks(self, incident_id):
        """신고별 STT 청크 조회"""
        with self.get_connection() as conn:
            rows = conn.execute(
                """SELECT id, seq, transcript_text, is_final, source, created_at
                   FROM stt_chunks WHERE incident_id = ?
                   ORDER BY seq ASC, id ASC""",
                (incident_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def insert_incident_file(self, incident_id, original_name, stored_name, file_path, mime_type=None, file_size=None):
        """신고 첨부 파일 저장"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO incident_files
                   (incident_id, original_name, stored_name, file_path, mime_type, file_size)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (incident_id, original_name, stored_name, file_path, mime_type, file_size)
            )
            return cursor.lastrowid

    def get_incident_files(self, incident_id):
        """신고별 첨부 파일 조회"""
        with self.get_connection() as conn:
            rows = conn.execute(
                """SELECT id, original_name, stored_name, file_path, mime_type, file_size, created_at
                   FROM incident_files WHERE incident_id = ?
                   ORDER BY id ASC""",
                (incident_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def insert_ml_result(self, incident_id, request_json=None, response_json=None, status="RECEIVED", error_message=None):
        """ML/LLM 결과 저장"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO ml_results
                   (incident_id, request_json, response_json, status, error_message)
                   VALUES (?, ?, ?, ?, ?)""",
                (incident_id, request_json, response_json, status, error_message)
            )
            return cursor.lastrowid

    def get_latest_ml_result(self, incident_id):
        """신고별 최신 ML/LLM 결과 조회"""
        with self.get_connection() as conn:
            row = conn.execute(
                """SELECT id, request_json, response_json, status, error_message, created_at
                   FROM ml_results WHERE incident_id = ?
                   ORDER BY id DESC LIMIT 1""",
                (incident_id,)
            ).fetchone()
            return dict(row) if row else None

    def insert_can_card(self, incident_id, conditions_json, actions_json, needs_json,
                       sop_json=None, priority=None, risk_score=None, rationale=None, llm_used=0):
        """CAN Card 저장"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO can_cards 
                   (incident_id, conditions_json, actions_json, needs_json, sop_json, priority, risk_score, rationale, llm_used)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (incident_id, conditions_json, actions_json, needs_json, sop_json, priority, risk_score, rationale, llm_used)
            )
            return cursor.lastrowid

    def insert_extracted_entity(self, incident_id, entity_key, entity_value=None, confidence=None, source="ml_service"):
        """추출 엔티티 저장"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO extracted_entities (incident_id, entity_key, entity_value, confidence, source)
                   VALUES (?, ?, ?, ?, ?)""",
                (incident_id, entity_key, entity_value, confidence, source)
            )
            return cursor.lastrowid

    def get_extracted_entities(self, incident_id):
        """신고별 추출 엔티티 조회"""
        with self.get_connection() as conn:
            rows = conn.execute(
                """SELECT entity_key, entity_value, confidence, source, created_at
                   FROM extracted_entities
                   WHERE incident_id = ?
                   ORDER BY id ASC""",
                (incident_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_latest_can_card(self, incident_id):
        """신고별 최신 CAN Card 조회"""
        with self.get_connection() as conn:
            row = conn.execute(
                """SELECT * FROM can_cards WHERE incident_id = ?
                   ORDER BY id DESC LIMIT 1""",
                (incident_id,)
            ).fetchone()
            if not row:
                return None

            card = dict(row)
            # 프론트엔드 사용 편의를 위해 JSON 문자열 컬럼을 파싱해서 함께 제공
            for key in ["conditions_json", "actions_json", "needs_json", "sop_json"]:
                raw = card.get(key)
                parsed_key = key.replace("_json", "")
                try:
                    card[parsed_key] = json.loads(raw) if raw else []
                except Exception:
                    card[parsed_key] = []
            return card

    def insert_analysis_log(self, incident_id, stage, input_json=None, output_json=None,
                           latency_ms=None, status="OK", error_message=None):
        """분석 로그 저장"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO analysis_logs 
                   (incident_id, stage, input_json, output_json, latency_ms, status, error_message)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (incident_id, stage, input_json, output_json, latency_ms, status, error_message)
            )
            return cursor.lastrowid

    def get_timeline(self, incident_id):
        """신고별 분석 타임라인 조회"""
        with self.get_connection() as conn:
            rows = conn.execute(
                """SELECT stage, status, latency_ms, error_message, created_at
                   FROM analysis_logs WHERE incident_id = ?
                   ORDER BY id ASC""",
                (incident_id,)
            ).fetchall()
            return [dict(row) for row in rows]


# 전역 DB 인스턴스
db = Database()
