"""Base de los errores de dominio."""


class DomainError(Exception):
    """Una regla de negocio impide la operación.

    El mensaje está pensado para mostrarse al usuario, en español. La capa HTTP traduce
    cada tipo de error a su código de respuesta en un solo lugar.
    """

    message: str = "No se pudo completar la operación."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.message
        super().__init__(self.message)
