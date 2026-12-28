import type { QueryClient } from '@tanstack/react-query';
import type { components } from '@/api/schema';
import { MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';
import { itemQueryKey, MY_ITEMS_QUERY_KEY } from './item';

type Item = components['schemas']['ItemResponse'];

/** Después de cambiar un objeto: su detalle queda con la respuesta, y se refrescan mis
 * objetos y los listados de los grupos (que cuelgan de la clave `['groups', id]`). */
export async function refreshAfterItemChange(queryClient: QueryClient, item: Item) {
  queryClient.setQueryData(itemQueryKey(item.id), item);
  await Promise.all([
    queryClient.invalidateQueries({ queryKey: MY_ITEMS_QUERY_KEY, exact: true }),
    queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY }),
  ]);
}
