import os
import sqlite3
import threading
import time
from datetime import datetime
from typing import Optional

import logging

logger = logging.getLogger(__name__)


class DynamicPronunciationManager:
    """
    Persistent pronunciation cache with optional LLM generation on cache miss.
    - Safe by default: if disabled or LLM not configured, falls back to mapper/heuristics.
    - Thread-safe writes; atomic transactions; WAL mode for reliability.
    """

    def __init__(self, db_path: str = "data/pronunciations.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self.enabled = os.getenv("PRONUN_DYNAMIC_ENABLED", "false").strip().lower() == "true"
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        # very light in-process rate limit (per 60s)
        self._last_llm_call_ts = 0.0
        self._llm_min_interval_s = 1.0
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        except Exception:
            pass
        self._setup_database()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
        except Exception:
            pass
        return conn

    def _setup_database(self):
        try:
            conn = self._connect()
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS pronunciation_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    original_name TEXT UNIQUE,
                    phonetic_spelling TEXT,
                    created_at TEXT,
                    verified INTEGER DEFAULT 0,
                    correction_count INTEGER DEFAULT 0
                )
                """
            )
            conn.commit()
        except Exception as e:
            logger.warning(f"Pronunciation DB setup warning: {e}")
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def get_from_cache_only(self, full_name: str) -> Optional[str]:
        try:
            conn = self._connect()
            cur = conn.cursor()
            cur.execute(
                "SELECT phonetic_spelling FROM pronunciation_cache WHERE original_name=?",
                (full_name,),
            )
            row = cur.fetchone()
            return row[0] if row else None
        except Exception as e:
            logger.debug(f"Pronunciation cache read error: {e}")
            return None
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _store(self, full_name: str, phonetic: str, verified: int = 0):
        with self._lock:
            try:
                conn = self._connect()
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO pronunciation_cache (original_name, phonetic_spelling, created_at, verified)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(original_name) DO UPDATE SET
                        phonetic_spelling=excluded.phonetic_spelling,
                        verified=CASE WHEN pronunciation_cache.verified=1 THEN 1 ELSE excluded.verified END,
                        correction_count=pronunciation_cache.correction_count + 1
                    """,
                    (full_name, phonetic, datetime.now().isoformat(), verified),
                )
                conn.commit()
            except Exception as e:
                logger.debug(f"Pronunciation cache write error: {e}")
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    def correct(self, full_name: str, phonetic: str):
        self._store(full_name, phonetic, verified=1)
        logger.info(f"✅ Pronunciation corrected: {full_name} → {phonetic}")

    def mark_verified(self, full_name: str):
        with self._lock:
            try:
                conn = self._connect()
                cur = conn.cursor()
                cur.execute(
                    "UPDATE pronunciation_cache SET verified=1 WHERE original_name=?",
                    (full_name,),
                )
                conn.commit()
            except Exception as e:
                logger.debug(f"Pronunciation verify error: {e}")
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    def get_or_generate(self, full_name: str) -> Optional[str]:
        # 1) cache
        cached = self.get_from_cache_only(full_name)
        if cached:
            logger.debug(f"Pronunciation cache hit: {full_name}")
            return cached

        # 2) if disabled or no LLM, return None to let caller fall back to current mapper
        if not self.enabled or not self.gemini_api_key:
            return None

        # 3) rate-limited LLM generation
        now = time.time()
        if now - self._last_llm_call_ts < self._llm_min_interval_s:
            return None
        self._last_llm_call_ts = now

        try:
            phonetic = self._generate_with_llm(full_name)
            if phonetic:
                self._store(full_name, phonetic)
                logger.info(f"🧠 LLM pronunciation generated: {full_name} → {phonetic}")
                return phonetic
        except Exception as e:
            logger.debug(f"LLM generation failed: {e}")
        return None

    def _generate_with_llm(self, full_name: str) -> Optional[str]:
        # Lazy import to avoid dependency if not used
        import google.generativeai as genai  # type: ignore

        genai.configure(api_key=self.gemini_api_key)
        prompt = (
            "Generate an English phonetic re-spelling for this Indian name so TTS pronounces it naturally. "
            "Use simple ASCII, hyphenate syllables as needed, keep it concise. "
            "Only return the phonetic spelling, nothing else. Name: " + full_name
        )
        model = genai.GenerativeModel('gemini-2.0-flash')
        resp = model.generate_content(prompt)
        text = (resp.text or '').strip()
        # Basic sanitization: collapse whitespace
        return " ".join(text.split()) if text else None


_dynamic_manager: Optional[DynamicPronunciationManager] = None


def get_dynamic_pronunciation_manager() -> DynamicPronunciationManager:
    global _dynamic_manager
    if _dynamic_manager is None:
        _dynamic_manager = DynamicPronunciationManager()
    return _dynamic_manager


