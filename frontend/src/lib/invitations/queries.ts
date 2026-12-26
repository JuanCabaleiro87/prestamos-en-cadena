import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { MY_INVITATIONS_QUERY_KEY } from '@/lib/groups/group';

async function fetchMyInvitations() {
  const { data, error, response } = await api.GET('/api/invitations');
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Las invitaciones pendientes que recibí. `enabled` en falso no las pide (sin sesión). */
export function useMyInvitations({ enabled = true }: { enabled?: boolean } = {}) {
  return useQuery({ queryKey: MY_INVITATIONS_QUERY_KEY, queryFn: fetchMyInvitations, enabled });
}
