'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import type { components } from '@/api/schema';
import { Button } from '@/components/ui/button';
import { canRequest, refreshAfterTransferChange } from '@/lib/transfers/transfer';

type Item = components['schemas']['ItemResponse'];

async function requestItem(itemId: string) {
  const { data, error, response } = await api.POST('/api/items/{item_id}/transfers', {
    params: { path: { item_id: itemId } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** "Pedir prestado": el pedido le llega a quien tiene el objeto (RN-19). */
export function RequestItemButton({ item, userId }: { item: Item; userId: string | undefined }) {
  const queryClient = useQueryClient();
  const request = useMutation({
    mutationFn: () => requestItem(item.id),
    // Con éxito o con un 409 (otro lo pidió antes), el objeto cambió: se refresca igual.
    onSettled: () => refreshAfterTransferChange(queryClient),
  });
  const detail = request.error instanceof ApiError ? request.error.detail : undefined;

  if (request.isSuccess) {
    return (
      <p className="text-sm">
        Listo, lo pediste. Ahora le toca responder a {item.holder.username}.{' '}
        <Link href="/pedidos" className="underline underline-offset-4">
          Ver mis pedidos
        </Link>
      </p>
    );
  }
  return (
    <div className="flex flex-col items-start gap-2">
      {canRequest(item, userId) && (
        <Button onClick={() => request.mutate()} disabled={request.isPending}>
          Pedir prestado
        </Button>
      )}
      {request.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </div>
  );
}
