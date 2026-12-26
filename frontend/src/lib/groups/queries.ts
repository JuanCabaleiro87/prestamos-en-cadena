import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { groupQueryKey, MY_GROUPS_QUERY_KEY } from './group';

async function fetchMyGroups() {
  const { data, response } = await api.GET('/api/groups');
  if (!data) throw new ApiError(response.status);
  return data;
}

/** Los grupos de los que soy miembro, por nombre. */
export function useMyGroups() {
  return useQuery({ queryKey: MY_GROUPS_QUERY_KEY, queryFn: fetchMyGroups });
}

async function fetchGroup(groupId: string) {
  const { data, error, response } = await api.GET('/api/groups/{group_id}', {
    params: { path: { group_id: groupId } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** El detalle de un grupo del que soy miembro, con sus miembros. */
export function useGroup(groupId: string) {
  return useQuery({ queryKey: groupQueryKey(groupId), queryFn: () => fetchGroup(groupId) });
}
