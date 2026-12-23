import { jwtVerify } from 'jose';

/** La misma cookie que pone el backend al registrarse o iniciar sesión. */
export const SESSION_COOKIE = 'session';

/**
 * Si el token de la cookie está firmado con `secret` y no venció.
 *
 * Lo usa el proxy de Next solo para decidir redirecciones, sin consultar al backend.
 * La seguridad la garantiza el backend, que valida la sesión en cada request.
 */
export async function hasValidSession(
  token: string | undefined,
  secret: string | undefined,
): Promise<boolean> {
  if (!token || !secret) {
    return false;
  }
  try {
    await jwtVerify(token, new TextEncoder().encode(secret), { algorithms: ['HS256'] });
    return true;
  } catch {
    return false;
  }
}
