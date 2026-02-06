"""
Sistema de logging estruturado com rotação de logs.
"""
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """Formata logs em JSON (uma linha por log)."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Converte log record em JSON."""
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Adiciona extra fields se houver
        if hasattr(record, 'extra_fields'):
            log_data.update(record.extra_fields)
        
        # Adiciona exception info se houver
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


class StructuredLogger:
    """Logger estruturado com suporte a contexto e campos extras."""
    
    def __init__(self, name: str, log_dir: Path = None, level: int = logging.INFO):
        """
        Inicializa logger.
        
        Args:
            name: Nome do logger
            log_dir: Diretório de logs (padrão: ./logs)
            level: Nível de log
        """
        self.log_dir = Path(log_dir or Path.cwd() / "logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self._logger = logging.getLogger(name)
        self._logger.setLevel(level)
        
        # Remove handlers antigos
        self._logger.handlers.clear()
        
        # Handler para arquivo (com rotação)
        log_file = self.log_dir / f"{name}.log"
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        file_handler.setFormatter(JSONFormatter())
        self._logger.addHandler(file_handler)
        
        # Handler para console (formato simples)
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        self._logger.addHandler(console_handler)
    
    def info(self, message: str, **kwargs):
        """Log info com campos extras."""
        self._log(logging.INFO, message, kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning com campos extras."""
        self._log(logging.WARNING, message, kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error com campos extras."""
        self._log(logging.ERROR, message, kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log debug com campos extras."""
        self._log(logging.DEBUG, message, kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical com campos extras."""
        self._log(logging.CRITICAL, message, kwargs)
    
    def _log(self, level: int, message: str, extra_fields: Dict[str, Any]):
        """Método interno para logging com campos extras."""
        record = self._logger.makeRecord(
            self._logger.name,
            level,
            "(unknown file)",
            0,
            message,
            (),
            None
        )
        record.extra_fields = extra_fields
        self._logger.handle(record)
    
    def get_last_lines(self, n: int = 100) -> list[str]:
        """Retorna as últimas n linhas do log."""
        log_file = self.log_dir / f"{self._logger.name}.log"
        
        if not log_file.exists():
            return ["Arquivo de log ainda não existe"]
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            return lines[-n:] if len(lines) > 0 else []
        except Exception as e:
            return [f"Erro ao ler log: {str(e)}"]


def get_logger(name: str, log_dir: Path = None) -> StructuredLogger:
    """Factory para criar loggers estruturados."""
    return StructuredLogger(name, log_dir=log_dir)
