"""Persistência em SQLite."""
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict
import json

from bot.config import SessionState, SessionConfig
from bot.utils.logger import StructuredLogger


class SQLiteStore:
    """Persistência de logs, ordens, sessões e PnL em SQLite."""
    
    def __init__(self, db_path: Path, logger: Optional[StructuredLogger] = None):
        """
        Inicializa store SQLite.
        
        Args:
            db_path: Caminho do arquivo .db
            logger: Logger estruturado
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logger
        
        # Inicializa schema
        self._init_schema()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Cria conexão com banco."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Permite acessar colunas por nome
        return conn
    
    def _init_schema(self):
        """Cria tabelas se não existirem."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Tabela de sessões
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                mode TEXT NOT NULL,
                strategy TEXT NOT NULL,
                broker TEXT NOT NULL,
                config JSON NOT NULL,
                status TEXT NOT NULL,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                stop_reason TEXT,
                trades_count INTEGER DEFAULT 0,
                pnl REAL DEFAULT 0,
                pnl_pct REAL DEFAULT 0,
                current_loss REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabela de ordens
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                order_type TEXT NOT NULL,
                status TEXT NOT NULL,
                filled_qty REAL DEFAULT 0,
                average_price REAL DEFAULT 0,
                commission REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                filled_at TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        """)
        
        # Tabela de eventos/logs estruturados
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                metadata JSON,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        """)
        
        # Índices para performance
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_sessions_created ON sessions (created_at DESC)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_orders_session ON orders (session_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_events_session ON events (session_id)"
        )
        
        conn.commit()
        conn.close()
        
        if self.logger:
            self.logger.debug("SQLite schema inicializado")
    
    def save_session(self, session: SessionState) -> bool:
        """Persiste estado da sessão."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            config_json = json.dumps({
                "mode": session.config.mode.value,
                "strategy": session.config.strategy,
                "broker": session.config.broker,
                "checklist": {
                    "authorized_capital": session.config.checklist.authorized_capital,
                    "max_session_loss_pct": session.config.checklist.max_session_loss_pct,
                    "max_trade_loss_pct": session.config.checklist.max_trade_loss_pct,
                    "allowed_assets": session.config.checklist.allowed_assets,
                    "max_trades": session.config.checklist.max_trades,
                    "session_duration_minutes": session.config.checklist.session_duration_minutes,
                }
            })
            
            cursor.execute("""
                INSERT OR REPLACE INTO sessions
                (id, mode, strategy, broker, config, status, start_time, end_time,
                 trades_count, pnl, pnl_pct, current_loss)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session.session_id,
                session.config.mode.value,
                session.config.strategy,
                session.config.broker,
                config_json,
                session.status.value,
                session.start_time,
                session.end_time,
                session.trades_count,
                session.pnl,
                session.pnl_pct,
                session.current_loss
            ))
            
            conn.commit()
            conn.close()
            return True
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao salvar sessão: {str(e)}")
            return False
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Retorna dados de uma sessão."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return dict(row)
            return None
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao carregar sessão: {str(e)}")
            return None
    
    def save_order(
        self,
        session_id: str,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        order_type: str,
        status: str,
        filled_qty: float = 0.0,
        average_price: float = 0.0,
        commission: float = 0.0
    ) -> bool:
        """Persiste uma ordem."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO orders
                (id, session_id, symbol, side, quantity, price, order_type, status,
                 filled_qty, average_price, commission)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                session_id,
                symbol,
                side,
                quantity,
                price,
                order_type,
                status,
                filled_qty,
                average_price,
                commission
            ))
            
            conn.commit()
            conn.close()
            return True
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao salvar ordem: {str(e)}")
            return False
    
    def get_session_orders(self, session_id: str) -> List[Dict]:
        """Retorna ordens de uma sessão."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT * FROM orders WHERE session_id = ? ORDER BY created_at",
                (session_id,)
            )
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao carregar ordens: {str(e)}")
            return []
    
    def save_event(
        self,
        session_id: Optional[str],
        level: str,
        message: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Persiste evento/log estruturado."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            metadata_json = json.dumps(metadata or {})
            
            cursor.execute("""
                INSERT INTO events (session_id, level, message, metadata)
                VALUES (?, ?, ?, ?)
            """, (session_id, level, message, metadata_json))
            
            conn.commit()
            conn.close()
            return True
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao salvar evento: {str(e)}")
            return False
    
    def get_session_events(self, session_id: str, limit: int = 100) -> List[Dict]:
        """Retorna eventos de uma sessão."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM events
                WHERE session_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (session_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in reversed(rows)]  # Ordem cronológica
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao carregar eventos: {str(e)}")
            return []
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict]:
        """Retorna últimas sessões."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, status, mode, strategy, start_time, end_time, pnl, pnl_pct
                FROM sessions
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        
        except Exception as e:
            if self.logger:
                self.logger.error(f"Erro ao carregar sessões: {str(e)}")
            return []
