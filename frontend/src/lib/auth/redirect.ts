/** Páginas que se ven sin sesión. Con la sesión iniciada no tiene sentido entrar. */
export const AUTH_PAGES = ['/ingresar', '/registro'];

const LOGIN_PAGE = '/ingresar';
const HOME_PAGE = '/';

function pathnameOf(path: string): string {
  return path.split('?', 1)[0];
}

/**
 * A dónde redirigir antes de mostrar `path` (ruta con su query), o `null` para dejarlo pasar.
 * La seguridad no depende de esto: el backend exige sesión en cada ruta igual.
 */
export function resolveRedirect(path: string, hasSession: boolean): string | null {
  const isAuthPage = AUTH_PAGES.includes(pathnameOf(path));
  if (hasSession) {
    return isAuthPage ? HOME_PAGE : null;
  }
  if (isAuthPage) {
    return null;
  }
  return path === HOME_PAGE ? LOGIN_PAGE : `${LOGIN_PAGE}?next=${encodeURIComponent(path)}`;
}

/**
 * El destino de vuelta (`?next=`) solo si es una ruta de este sitio; si no, la página inicial.
 * `//ejemplo.com` y `/\ejemplo.com` empiezan con `/` pero el navegador los lee como otro sitio.
 */
export function safeNext(next: string | null): string {
  if (!next?.startsWith('/') || next.startsWith('//') || next.startsWith('/\\')) {
    return HOME_PAGE;
  }
  return next;
}
