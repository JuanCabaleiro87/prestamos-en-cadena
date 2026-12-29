import type { QueryClient } from '@tanstack/react-query';
import type { components } from '@/api/schema';
import { MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';
import { MY_ITEMS_QUERY_KEY } from '@/lib/items/item';

export type Transfer = components['schemas']['TransferResponse'];
export type TransferAction = components['schemas']['TransferAction'];

/** Clave de mis traspasos en curso en la caché de TanStack Query. */
export const MY_TRANSFERS_QUERY_KEY = ['transfers'] as const;

/** Después de pedir o de responder un pedido cambia el estado del objeto: se refrescan
 * mis traspasos, los objetos (detalle y "mis objetos") y los listados de los grupos. */
export async function refreshAfterTransferChange(queryClient: QueryClient) {
  await Promise.all([
    queryClient.invalidateQueries({ queryKey: MY_TRANSFERS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: MY_ITEMS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY }),
  ]);
}
