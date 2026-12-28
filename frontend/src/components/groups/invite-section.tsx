'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useDeferredValue, useState } from 'react';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { Field, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { CANDIDATE_SEARCH_MIN, groupQueryKey } from '@/lib/groups/group';
import { useCandidates, useGroupInvitations } from '@/lib/groups/queries';

const errorMessage = (error: Error | null) =>
  error instanceof ApiError ? (error.detail ?? UNEXPECTED_ERROR_MESSAGE) : UNEXPECTED_ERROR_MESSAGE;

/** Buscar usuarios, invitarlos y ver o cancelar las invitaciones pendientes del grupo. */
export function InviteSection({ groupId }: { groupId: string }) {
  const queryClient = useQueryClient();
  const [text, setText] = useState('');
  // Mientras se escribe, la búsqueda usa el valor anterior: no se dispara un pedido por tecla
  // con la pantalla trabada.
  const deferredText = useDeferredValue(text);
  const candidates = useCandidates(groupId, deferredText);
  const pending = useGroupInvitations(groupId);
  // Detalle, búsquedas e invitaciones del grupo cuelgan de la misma clave.
  const refresh = () => queryClient.invalidateQueries({ queryKey: groupQueryKey(groupId) });

  const invite = useMutation({
    mutationFn: async (username: string) => {
      const { error, response } = await api.POST('/api/groups/{group_id}/invitations', {
        params: { path: { group_id: groupId } },
        body: { username },
      });
      if (!response.ok) throw new ApiError(response.status, error);
    },
    onSuccess: refresh,
  });

  const cancel = useMutation({
    mutationFn: async (invitationId: string) => {
      const { error, response } = await api.DELETE(
        '/api/groups/{group_id}/invitations/{invitation_id}',
        { params: { path: { group_id: groupId, invitation_id: invitationId } } },
      );
      if (!response.ok) throw new ApiError(response.status, error);
    },
    onSuccess: refresh,
  });

  const searching = text.trim().length >= CANDIDATE_SEARCH_MIN;

  return (
    <section className="flex flex-col gap-6">
      <div className="flex flex-col gap-3">
        <h2 className="text-lg font-medium">Invitar</h2>
        <Field>
          <FieldLabel htmlFor="candidate-search">Buscar a quién invitar</FieldLabel>
          <Input
            id="candidate-search"
            placeholder="Escribí parte del nombre de usuario"
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
        </Field>
        {searching && candidates.data?.length === 0 && (
          <p className="text-muted-foreground text-sm">Nadie con ese nombre para invitar.</p>
        )}
        {searching && candidates.data && candidates.data.length > 0 && (
          <ul
            aria-label="Resultados de la búsqueda"
            className="flex flex-col divide-y rounded-lg border"
          >
            {candidates.data.map((candidate) => (
              <li key={candidate.id} className="flex items-center justify-between gap-2 px-4 py-2">
                {candidate.username}
                <Button
                  size="sm"
                  aria-label={`Invitar a ${candidate.username}`}
                  disabled={invite.isPending}
                  onClick={() => invite.mutate(candidate.username)}
                >
                  Invitar
                </Button>
              </li>
            ))}
          </ul>
        )}
        {invite.isError && (
          <p role="alert" className="text-destructive text-sm">
            {errorMessage(invite.error)}
          </p>
        )}
      </div>

      <div className="flex flex-col gap-3">
        <h2 className="text-lg font-medium">Invitaciones pendientes</h2>
        {pending.data?.length === 0 && (
          <p className="text-muted-foreground text-sm">No hay invitaciones pendientes.</p>
        )}
        {pending.data && pending.data.length > 0 && (
          <ul
            aria-label="Invitaciones pendientes"
            className="flex flex-col divide-y rounded-lg border"
          >
            {pending.data.map((invitation) => (
              <li key={invitation.id} className="flex items-center justify-between gap-2 px-4 py-2">
                {invitation.invitee_username}
                <Button
                  size="sm"
                  variant="outline"
                  aria-label={`Cancelar la invitación de ${invitation.invitee_username}`}
                  disabled={cancel.isPending}
                  onClick={() => cancel.mutate(invitation.id)}
                >
                  Cancelar
                </Button>
              </li>
            ))}
          </ul>
        )}
        {cancel.isError && (
          <p role="alert" className="text-destructive text-sm">
            {errorMessage(cancel.error)}
          </p>
        )}
      </div>
    </section>
  );
}
