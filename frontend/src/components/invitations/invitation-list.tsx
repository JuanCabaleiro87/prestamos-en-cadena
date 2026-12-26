'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { MY_GROUPS_QUERY_KEY, MY_INVITATIONS_QUERY_KEY } from '@/lib/groups/group';
import { useMyInvitations } from '@/lib/invitations/queries';

type Answer = 'accept' | 'reject';

async function answerInvitation({ id, answer }: { id: string; answer: Answer }) {
  const path =
    answer === 'accept'
      ? '/api/invitations/{invitation_id}/accept'
      : '/api/invitations/{invitation_id}/reject';
  const { error, response } = await api.POST(path, {
    params: { path: { invitation_id: id } },
  });
  if (!response.ok) throw new ApiError(response.status, error);
}

/** Las invitaciones que recibí, para aceptarlas o rechazarlas. */
export function InvitationList() {
  const queryClient = useQueryClient();
  const { data: invitations, isPending, isError } = useMyInvitations();

  const answer = useMutation({
    mutationFn: answerInvitation,
    onSuccess: (_result, { answer }) =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: MY_INVITATIONS_QUERY_KEY }),
        // Al aceptar, el grupo nuevo tiene que aparecer en "Tus grupos".
        answer === 'accept' && queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY }),
      ]),
  });
  const detail = answer.error instanceof ApiError ? answer.error.detail : undefined;

  if (isPending) return <p className="text-muted-foreground">Buscando tus invitaciones…</p>;
  if (isError) return <p role="alert">{UNEXPECTED_ERROR_MESSAGE}</p>;

  return (
    <div className="flex flex-col gap-3">
      {invitations.length === 0 ? (
        <p className="text-muted-foreground">
          No tenés invitaciones pendientes. Cuando alguien te sume a su grupo, aparece acá.
        </p>
      ) : (
        <ul className="flex flex-col divide-y rounded-lg border">
          {invitations.map((invitation) => (
            <li
              key={invitation.id}
              className="flex flex-wrap items-center justify-between gap-3 px-4 py-3"
            >
              <span>
                {invitation.invited_by_username} te invitó a{' '}
                <span className="font-medium">{invitation.group_name}</span>
              </span>
              <span className="flex gap-2">
                <Button
                  size="sm"
                  aria-label={`Aceptar la invitación a ${invitation.group_name}`}
                  disabled={answer.isPending}
                  onClick={() => answer.mutate({ id: invitation.id, answer: 'accept' })}
                >
                  Aceptar
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  aria-label={`Rechazar la invitación a ${invitation.group_name}`}
                  disabled={answer.isPending}
                  onClick={() => answer.mutate({ id: invitation.id, answer: 'reject' })}
                >
                  Rechazar
                </Button>
              </span>
            </li>
          ))}
        </ul>
      )}
      {answer.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </div>
  );
}
