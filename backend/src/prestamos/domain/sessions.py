"""Reglas de la sesión."""

from datetime import timedelta

# Una sesión dura 7 días desde el registro o el inicio de sesión, sin renovarse.
SESSION_DURATION = timedelta(days=7)
