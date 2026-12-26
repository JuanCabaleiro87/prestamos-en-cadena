'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';

async function leaveGroup(groupId: string) {
  const { error, response } = await api.POST('/api/groups/{group_id}/leave', {
    params: { path: { group_id: groupId } },
  });
  if (!response.ok) throw new ApiError(response.status, error);
}

/** Salir del grupo, con confirmación. Si el backend no lo permite, muestra por qué. */
export function LeaveGroupButton({ groupId, groupName }: { groupId: string; groupName: string }) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const leave = useMutation({
    mutationFn: () => leaveGroup(groupId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY });
      router.push('/');
    },
  });
  const detail = leave.error instanceof ApiError ? leave.error.detail : undefined;

  return (
    <div className="flex flex-col items-start gap-2">
      <ConfirmDialog
        trigger="Salir del grupo"
        title={`¿Salir de ${groupName}?`}
        description="Vas a dejar de ver el grupo y sus objetos. Para volver, alguien te tiene que invitar de nuevo."
        confirm="Sí, salir"
        disabled={leave.isPending}
        onConfirm={() => leave.mutate()}
      />
      {leave.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </div>
  );
}
