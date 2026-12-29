'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import type { components } from '@/api/schema';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { Button } from '@/components/ui/button';
import { refreshAfterTransferChange } from '@/lib/transfers/transfer';

type Item = components['schemas']['ItemResponse'];
type ItemAction = components['schemas']['ItemAction'];

/** La ruta de la API de cada acción. */
const ACTION_PATHS = {
  request: '/api/items/{item_id}/transfers',
  return: '/api/items/{item_id}/return',
  reclaim: '/api/items/{item_id}/reclaim',
} as const;

async function act(itemId: string, action: ItemAction) {
  const { error, response } = await api.POST(ACTION_PATHS[action], {
    params: { path: { item_id: itemId } },
  });
  if (!response.ok) throw new ApiError(response.status, error);
}

/** Qué se le dice a quien hizo la acción, cuando salió bien. */
function successText(item: Item, action: ItemAction) {
  if (action === 'request')
    return `Listo, lo pediste. Ahora le toca responder a ${item.holder.username}.`;
  if (action === 'return')
    return `Listo. Falta que ${item.owner.username} confirme que lo recibió.`;
  return null;
}

/** Pedir, devolver o reclamar el objeto, según las acciones que la API dice que le tocan
 * a quien mira (`actions`): la interfaz no repite las reglas (RN-18, RN-24, RN-25). */
export function ItemActions({ item }: { item: Item }) {
  const queryClient = useQueryClient();
  const mutation = useMutation({
    mutationFn: (action: ItemAction) => act(item.id, action),
    // Con éxito o con un 409 (otro se adelantó), el objeto cambió: se refresca igual.
    onSettled: () => refreshAfterTransferChange(queryClient),
  });
  const detail = mutation.error instanceof ApiError ? mutation.error.detail : undefined;
  const done = mutation.isSuccess ? successText(item, mutation.variables) : null;

  if (done) {
    return (
      <p className="text-sm">
        {done}{' '}
        <Link href="/pedidos" className="underline underline-offset-4">
          Ver mis pedidos
        </Link>
      </p>
    );
  }
  const pending = mutation.isPending;
  return (
    <div className="flex flex-col items-start gap-2">
      <div className="flex flex-wrap gap-2">
        {item.actions.includes('request') && (
          <Button onClick={() => mutation.mutate('request')} disabled={pending}>
            Pedir prestado
          </Button>
        )}
        {item.actions.includes('return') && (
          <ConfirmDialog
            trigger="Devolver"
            title={`¿Se lo devolvés a ${item.owner.username}?`}
            description={`El objeto queda en camino hasta que ${item.owner.username} confirme que lo recibió. Si alguien te lo había pedido, ese pedido se cancela.`}
            confirm="Sí, devolver"
            disabled={pending}
            onConfirm={() => mutation.mutate('return')}
          />
        )}
        {item.actions.includes('reclaim') && (
          <ConfirmDialog
            trigger="Reclamar"
            title={`¿Reclamar ${item.name}?`}
            description="Vas a pedir que te lo devuelvan: se cancela cualquier traspaso en curso y el objeto queda reclamado hasta que confirmes que lo recibiste. Mientras tanto, solo te lo pueden devolver."
            confirm="Sí, reclamar"
            disabled={pending}
            onConfirm={() => mutation.mutate('reclaim')}
          />
        )}
      </div>
      {mutation.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </div>
  );
}
