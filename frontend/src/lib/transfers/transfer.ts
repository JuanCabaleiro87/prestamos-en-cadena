import type { QueryClient } from '@tanstack/react-query';
import type { components } from '@/api/schema';
import { MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';
import { MY_ITEMS_QUERY_KEY } from '@/lib/items/item';

export type Transfer = components['schemas']['TransferResponse'];
export type TransferAction = components['schemas']['TransferAction'];
type Item = components['schemas']['ItemResponse'];

/** Clave de mis traspasos en curso en la caché de TanStack Query. */
export const MY_TRANSFERS_QUERY_KEY = ['transfers'] as const;

/** Si `userId` puede pedir el objeto: no es suyo, no lo tiene y no está en traspaso
 * (RN-18, S-09). El backend lo vuelve a validar; acá solo decide si se muestra el botón. */
export function canRequest(item: Item, userId: string | undefined) {
  return (
    userId !== undefined &&
    item.owner.id !== userId &&
    item.holder.id !== userId &&
    item.state !== 'in_transfer'
  );
}

/** Después de pedir o de responder un pedido cambia el estado del objeto: se refrescan
 * mis traspasos, los objetos (detalle y "mis objetos") y los listados de los grupos. */
export async function refreshAfterTransferChange(queryClient: QueryClient) {
  await Promise.all([
    queryClient.invalidateQueries({ queryKey: MY_TRANSFERS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: MY_ITEMS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY }),
  ]);
}
