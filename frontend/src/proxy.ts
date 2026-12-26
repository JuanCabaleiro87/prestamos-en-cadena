import { type NextRequest, NextResponse } from 'next/server';
import { resolveRedirect } from '@/lib/auth/redirect';
import { hasValidSession, SESSION_COOKIE } from '@/lib/auth/session';

/** Redirige según la sesión antes de mostrar una página. El backend valida todo igual. */
export async function proxy(request: NextRequest): Promise<NextResponse> {
  const hasSession = await hasValidSession(
    request.cookies.get(SESSION_COOKIE)?.value,
    process.env.JWT_SECRET,
  );
  const { pathname, search } = request.nextUrl;
  const destination = resolveRedirect(`${pathname}${search}`, hasSession);
  return destination
    ? NextResponse.redirect(new URL(destination, request.url))
    : NextResponse.next();
}

export const config = {
  // Todas las páginas, salvo la API (la protege el backend), los archivos de Next y los
  // estáticos con extensión (favicon, imágenes).
  matcher: ['/((?!api|_next/static|_next/image|.*\\..*).*)'],
};
