'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { FieldError, FieldGroup } from '@/components/ui/field';
import {
  type GroupInput,
  groupQueryKey,
  groupSchema,
  MY_GROUPS_QUERY_KEY,
} from '@/lib/groups/group';
import { GroupFields } from './group-fields';

interface EditGroupFormProps {
  groupId: string;
  name: string;
  description: string | null;
  onDone: () => void;
}

/** Edición del nombre y la descripción. Una descripción vacía la borra. */
export function EditGroupForm({ groupId, name, description, onDone }: EditGroupFormProps) {
  const queryClient = useQueryClient();
  const form = useForm<GroupInput>({
    resolver: zodResolver(groupSchema),
    defaultValues: { name, description: description ?? '' },
  });

  const save = useMutation({
    mutationFn: async (body: GroupInput) => {
      const { data, error, response } = await api.PATCH('/api/groups/{group_id}', {
        params: { path: { group_id: groupId } },
        body,
      });
      if (!data) throw new ApiError(response.status, error);
      return data;
    },
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: groupQueryKey(groupId) }),
        queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY, exact: true }),
      ]);
      onDone();
    },
    onError: (error) => {
      const detail = error instanceof ApiError ? error.detail : undefined;
      form.setError('root', { message: detail ?? UNEXPECTED_ERROR_MESSAGE });
    },
  });

  return (
    <form noValidate onSubmit={form.handleSubmit((values) => save.mutate(values))}>
      <FieldGroup>
        <GroupFields form={form} />
        <FieldError errors={[form.formState.errors.root]} />
        <div className="flex gap-2">
          <Button type="submit" disabled={save.isPending}>
            Guardar
          </Button>
          <Button type="button" variant="outline" onClick={onDone}>
            Cancelar
          </Button>
        </div>
      </FieldGroup>
    </form>
  );
}
