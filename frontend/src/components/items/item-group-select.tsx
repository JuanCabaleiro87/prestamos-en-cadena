'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field';
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select';
import { useMyGroups } from '@/lib/groups/queries';
import { refreshAfterItemChange } from '@/lib/items/cache';

interface ItemGroupSelectProps {
  itemId: string;
  groupId: string | null;
  /** Solo se cambia de grupo si el objeto lo tiene su dueño (RN-11). */
  withOwner: boolean;
}

async function setGroup(itemId: string, groupId: string | null) {
  const { data, error, response } = await api.PUT('/api/items/{item_id}/group', {
    params: { path: { item_id: itemId } },
    body: { group_id: groupId },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** El grupo del objeto, entre los míos, o ninguno (RN-10, S-04). */
export function ItemGroupSelect({ itemId, groupId, withOwner }: ItemGroupSelectProps) {
  const queryClient = useQueryClient();
  const { data: groups } = useMyGroups();
  const move = useMutation({
    mutationFn: (next: string | null) => setGroup(itemId, next),
    onSuccess: (item) => refreshAfterItemChange(queryClient, item),
  });
  const detail = move.error instanceof ApiError ? move.error.detail : undefined;

  return (
    <Field>
      <FieldLabel htmlFor="item-group">Grupo</FieldLabel>
      <NativeSelect
        id="item-group"
        className="w-full"
        value={groupId ?? ''}
        disabled={!withOwner || move.isPending}
        onChange={(event) => move.mutate(event.target.value || null)}
      >
        <NativeSelectOption value="">Sin grupo (solo lo ves vos)</NativeSelectOption>
        {groups?.map((group) => (
          <NativeSelectOption key={group.id} value={group.id}>
            {group.name}
          </NativeSelectOption>
        ))}
      </NativeSelect>
      <FieldDescription>
        Los miembros del grupo lo ven y, más adelante, lo van a poder pedir.
      </FieldDescription>
      {move.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </Field>
  );
}
