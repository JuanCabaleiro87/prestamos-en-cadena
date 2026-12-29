import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { MY_TRANSFERS_QUERY_KEY } from './transfer';

async function fetchMyTransfers() {
  const { data, error, response } = await api.GET('/api/transfers');
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Mis traspasos en curso, del más nuevo al más viejo. `enabled` en falso no los pide
 * (sin sesión). Se refrescan al volver a la pestaña: las notificaciones llegan después. */
export function useMyTransfers({ enabled = true }: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: MY_TRANSFERS_QUERY_KEY,
    queryFn: fetchMyTransfers,
    enabled,
    refetchOnWindowFocus: true,
  });
}
