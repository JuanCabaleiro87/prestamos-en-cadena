import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { MY_GROUPS_QUERY_KEY } from './group';

async function fetchMyGroups() {
  const { data, response } = await api.GET('/api/groups');
  if (!data) throw new ApiError(response.status);
  return data;
}

/** Los grupos de los que soy miembro, por nombre. */
export function useMyGroups() {
  return useQuery({ queryKey: MY_GROUPS_QUERY_KEY, queryFn: fetchMyGroups });
}
