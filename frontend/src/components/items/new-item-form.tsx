'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { FieldError, FieldGroup } from '@/components/ui/field';
import { type ItemInput, itemSchema, MY_ITEMS_QUERY_KEY } from '@/lib/items/item';
import { ItemFields } from './item-fields';

async function createItem(values: ItemInput) {
  const { data, error, response } = await api.POST('/api/items', {
    body: {
      name: values.name,
      description: values.description || null,
      category: values.category,
      image_url: values.image_url || null,
      requires_approval: values.requires_approval,
    },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Alta de un objeto, sin grupo: el grupo se elige después, en su página. */
export function NewItemForm() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const form = useForm<ItemInput>({
    resolver: zodResolver(itemSchema),
    defaultValues: {
      name: '',
      description: '',
      category: '',
      image_url: '',
      // `consultar` es verdadero por defecto (S-02).
      requires_approval: true,
    },
  });

  const create = useMutation({
    mutationFn: createItem,
    onSuccess: async (item) => {
      await queryClient.invalidateQueries({ queryKey: MY_ITEMS_QUERY_KEY });
      router.push(`/objetos/${item.id}`);
    },
    onError: (error) => {
      const detail = error instanceof ApiError ? error.detail : undefined;
      form.setError('root', { message: detail ?? UNEXPECTED_ERROR_MESSAGE });
    },
  });

  return (
    <form noValidate onSubmit={form.handleSubmit((values) => create.mutate(values))}>
      <FieldGroup>
        <ItemFields form={form} />
        <FieldError errors={[form.formState.errors.root]} />
        <Button type="submit" disabled={create.isPending}>
          Cargar objeto
        </Button>
      </FieldGroup>
    </form>
  );
}
