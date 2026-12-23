"""Puerto del reloj.

La lógica de negocio nunca llama a `datetime.now()`: pide la hora al reloj, que en los
tests se reemplaza por uno fijo.
"""

from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """La hora actual, con zona horaria UTC."""
        ...
