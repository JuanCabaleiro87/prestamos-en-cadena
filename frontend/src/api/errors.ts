/** Respuesta no exitosa de la API, con su código y, si lo trae, el mensaje del servidor. */
export class ApiError extends Error {
  readonly detail: string | undefined;

  constructor(
    readonly status: number,
    body?: unknown,
  ) {
    super(`La API respondió ${status}.`);
    this.detail = detailOf(body);
  }
}

/** FastAPI manda `detail` como texto (errores de negocio) o como lista (validación). */
function detailOf(body: unknown): string | undefined {
  if (typeof body !== 'object' || body === null || !('detail' in body)) return undefined;
  return typeof body.detail === 'string' ? body.detail : undefined;
}

export const HTTP_UNAUTHORIZED = 401;
export const HTTP_FORBIDDEN = 403;
export const HTTP_NOT_FOUND = 404;
export const HTTP_CONFLICT = 409;
export const HTTP_TOO_MANY_REQUESTS = 429;

export const TOO_MANY_REQUESTS_MESSAGE =
  'Demasiados intentos seguidos. Respirá hondo y probá de nuevo en un minuto.';
export const UNEXPECTED_ERROR_MESSAGE =
  'Algo salió mal de nuestro lado. Probá de nuevo en un rato.';
