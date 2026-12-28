'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';
import { itemQueryKey, MY_ITEMS_QUERY_KEY } from '@/lib/items/item';

async function deleteItem(itemId: string) {
  const { error, response } = await api.DELETE('/api/items/{item_id}', {
    params: { path: { item_id: itemId } },
  });
  if (!response.ok) throw new ApiError(response.status, error);
}

interface DeleteItemButtonProps {
  itemId: string;
  name: string;
  /** Solo se elimina si el objeto lo tiene su dueño (RN-11). */
  withOwner: boolean;
}

/** Eliminar el objeto, con confirmación. Al terminar vuelve a mis objetos. */
export function DeleteItemButton({ itemId, name, withOwner }: DeleteItemButtonProps) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const remove = useMutation({
    mutationFn: () => deleteItem(itemId),
    onSuccess: async () => {
      queryClient.removeQueries({ queryKey: itemQueryKey(itemId) });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: MY_ITEMS_QUERY_KEY, exact: true }),
        queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY }),
      ]);
      router.push('/objetos');
    },
  });
  const detail = remove.error instanceof ApiError ? remove.error.detail : undefined;

  return (
    <div className="flex flex-col items-start gap-2">
      <ConfirmDialog
        trigger="Eliminar"
        title={`¿Eliminar ${name}?`}
        description="El objeto desaparece de la app, no de tu casa. Esto no se puede deshacer."
        confirm="Sí, eliminar"
        disabled={!withOwner || remove.isPending}
        onConfirm={() => remove.mutate()}
      />
      {remove.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </div>
  );
}
