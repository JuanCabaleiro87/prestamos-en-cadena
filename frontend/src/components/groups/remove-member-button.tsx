'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { groupQueryKey } from '@/lib/groups/group';

interface RemoveMemberButtonProps {
  groupId: string;
  userId: string;
  username: string;
}

/** Quitar a un miembro, con confirmación. Si el backend no lo permite, muestra por qué. */
export function RemoveMemberButton({ groupId, userId, username }: RemoveMemberButtonProps) {
  const queryClient = useQueryClient();
  const remove = useMutation({
    mutationFn: async () => {
      const { error, response } = await api.DELETE('/api/groups/{group_id}/members/{user_id}', {
        params: { path: { group_id: groupId, user_id: userId } },
      });
      if (!response.ok) throw new ApiError(response.status, error);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: groupQueryKey(groupId) }),
  });
  const detail = remove.error instanceof ApiError ? remove.error.detail : undefined;

  return (
    <div className="flex flex-col items-end gap-1">
      <ConfirmDialog
        trigger="Quitar"
        triggerLabel={`Quitar a ${username}`}
        title={`¿Quitar a ${username}?`}
        description="Deja de ver el grupo y sus objetos. Lo podés volver a invitar cuando quieras."
        confirm="Sí, quitar"
        disabled={remove.isPending}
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
