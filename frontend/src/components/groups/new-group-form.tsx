'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { FieldError, FieldGroup } from '@/components/ui/field';
import { type GroupInput, groupSchema, MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';
import { GroupFields } from './group-fields';

async function createGroup({ name, description }: GroupInput) {
  const { data, error, response } = await api.POST('/api/groups', {
    body: { name, description: description || null },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Alta de un grupo: quien lo crea queda como administrador. Al terminar lleva al grupo. */
export function NewGroupForm() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const form = useForm<GroupInput>({
    resolver: zodResolver(groupSchema),
    defaultValues: { name: '', description: '' },
  });

  const create = useMutation({
    mutationFn: createGroup,
    onSuccess: async (group) => {
      await queryClient.invalidateQueries({ queryKey: MY_GROUPS_QUERY_KEY });
      router.push(`/grupos/${group.id}`);
    },
    onError: (error) => {
      const detail = error instanceof ApiError ? error.detail : undefined;
      form.setError('root', { message: detail ?? UNEXPECTED_ERROR_MESSAGE });
    },
  });

  return (
    <form noValidate onSubmit={form.handleSubmit((values) => create.mutate(values))}>
      <FieldGroup>
        <GroupFields form={form} />
        <FieldError errors={[form.formState.errors.root]} />
        <Button type="submit" disabled={create.isPending}>
          Crear grupo
        </Button>
      </FieldGroup>
    </form>
  );
}
