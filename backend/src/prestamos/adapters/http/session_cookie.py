"""La cookie que lleva el token de sesión."""

from fastapi import Response

from prestamos.domain.sessions import SESSION_DURATION

SESSION_COOKIE = "session"


def set_session_cookie(response: Response, token: str, *, secure: bool) -> None:
    """Guarda el token en una cookie que el JavaScript de la página no puede leer.

    - `httponly`: si alguien inyecta un script en la página, no puede robar la sesión.
    - `samesite="lax"`: el navegador no la manda en un POST que viene de otro sitio (CSRF).
    - `secure`: solo viaja por https. Se desactiva en desarrollo local, que usa http.
    """
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_DURATION.total_seconds()),
        path="/",
        httponly=True,
        samesite="lax",
        secure=secure,
    )


def clear_session_cookie(response: Response, *, secure: bool) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=secure)
