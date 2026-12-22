"""Configuración del logging estructurado con structlog.

Cada evento es un diccionario (`event` + campos clave-valor) que se renderiza como JSON
(CI y producción) o como texto legible (desarrollo). Los logs de la biblioteca estándar
(Uvicorn, SQLAlchemy) pasan por los mismos procesadores, así todo sale con el mismo formato.
"""

import logging
import sys
from typing import Literal

import structlog
from structlog.typing import Processor

type LogFormat = Literal["console", "json"]
type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


def configure_logging(log_format: LogFormat, log_level: LogLevel) -> None:
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
    ]
    renderer: Processor
    if log_format == "json":
        shared_processors.append(structlog.processors.dict_tracebacks)
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer()

    level = logging.getLevelNamesMapping()[log_level]
    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(),
        # Sin caché, para que los tests puedan capturar los eventos con capture_logs().
        cache_logger_on_first_use=False,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared_processors,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, renderer],
        )
    )
    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(level)
    # El access log de Uvicorn duplicaría el evento "request" del middleware.
    logging.getLogger("uvicorn.access").disabled = True
