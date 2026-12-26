import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError, HTTP_UNAUTHORIZED } from '@/api/errors';

/** Clave de la sesión en la caché de TanStack Query: el usuario actual, o null sin sesión. */
export const SESSION_QUERY_KEY = ['session'] as const;

async function fetchSession() {
  const { data, response } = await api.GET('/api/auth/me');
  if (data) return data;
  if (response.status === HTTP_UNAUTHORIZED) return null;
  throw new ApiError(response.status);
}

/** El usuario de la sesión, leído del backend (no del token), o null si no hay sesión. */
export function useSession() {
  return useQuery({ queryKey: SESSION_QUERY_KEY, queryFn: fetchSession });
}
