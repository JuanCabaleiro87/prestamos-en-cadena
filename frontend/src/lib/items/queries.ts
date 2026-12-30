import { useQuery } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import {
  CATEGORIES_QUERY_KEY,
  custodyQueryKey,
  groupItemsQueryKey,
  itemQueryKey,
  MY_ITEMS_QUERY_KEY,
} from './item';

async function fetchMyItems() {
  const { data, response } = await api.GET('/api/items');
  if (!data) throw new ApiError(response.status);
  return data;
}

/** Mis objetos, por nombre, con el grupo de cada uno. */
export function useMyItems() {
  return useQuery({ queryKey: MY_ITEMS_QUERY_KEY, queryFn: fetchMyItems });
}

async function fetchItem(itemId: string) {
  const { data, error, response } = await api.GET('/api/items/{item_id}', {
    params: { path: { item_id: itemId } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** El detalle de un objeto que puedo ver: mío o de un grupo del que soy miembro. */
export function useItem(itemId: string) {
  return useQuery({ queryKey: itemQueryKey(itemId), queryFn: () => fetchItem(itemId) });
}

async function fetchGroupItems(groupId: string) {
  const { data, error, response } = await api.GET('/api/groups/{group_id}/items', {
    params: { path: { group_id: groupId } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Los objetos de un grupo del que soy miembro, por nombre. */
export function useGroupItems(groupId: string) {
  return useQuery({
    queryKey: groupItemsQueryKey(groupId),
    queryFn: () => fetchGroupItems(groupId),
  });
}

async function fetchCategories() {
  const { data, response } = await api.GET('/api/categories');
  if (!data) throw new ApiError(response.status);
  return data;
}

/** El listado fijo de categorías: no cambia, así que se pide una sola vez. */
export function useCategories() {
  return useQuery({
    queryKey: CATEGORIES_QUERY_KEY,
    queryFn: fetchCategories,
    staleTime: Infinity,
  });
}

async function fetchCustody(itemId: string) {
  const { data, error, response } = await api.GET('/api/items/{item_id}/custody', {
    params: { path: { item_id: itemId } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** La cadena de custodia de un objeto mío, del tramo más reciente al más viejo (RN-29). */
export function useCustody(itemId: string) {
  return useQuery({ queryKey: custodyQueryKey(itemId), queryFn: () => fetchCustody(itemId) });
}
