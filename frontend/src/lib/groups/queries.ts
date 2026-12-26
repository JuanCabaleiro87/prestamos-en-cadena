import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { CANDIDATE_SEARCH_MIN, groupQueryKey, MY_GROUPS_QUERY_KEY } from './group';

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

async function fetchCandidates(groupId: string, q: string) {
  const { data, error, response } = await api.GET('/api/groups/{group_id}/candidates', {
    params: { path: { group_id: groupId }, query: { q } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Usuarios para invitar cuyo nombre contiene `q`. Solo busca desde 2 letras. */
export function useCandidates(groupId: string, q: string) {
  const text = q.trim();
  return useQuery({
    queryKey: [...groupQueryKey(groupId), 'candidates', text],
    queryFn: () => fetchCandidates(groupId, text),
    enabled: text.length >= CANDIDATE_SEARCH_MIN,
  });
}

async function fetchGroupInvitations(groupId: string) {
  const { data, error, response } = await api.GET('/api/groups/{group_id}/invitations', {
    params: { path: { group_id: groupId } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Las invitaciones pendientes de un grupo que administro. */
export function useGroupInvitations(groupId: string) {
  return useQuery({
    queryKey: [...groupQueryKey(groupId), 'invitations'],
    queryFn: () => fetchGroupInvitations(groupId),
  });
}
