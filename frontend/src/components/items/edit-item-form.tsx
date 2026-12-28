'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { api } from '@/api/client';
import type { components } from '@/api/schema';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { FieldError, FieldGroup } from '@/components/ui/field';
import { refreshAfterItemChange } from '@/lib/items/cache';
import { type ItemInput, itemSchema } from '@/lib/items/item';
import { ItemFields } from './item-fields';

type Item = components['schemas']['ItemResponse'];

/** Edición de los datos del objeto. Una descripción o una imagen vacía la borra. */
export function EditItemForm({ item, onDone }: { item: Item; onDone: () => void }) {
  const queryClient = useQueryClient();
  const form = useForm<ItemInput>({
    resolver: zodResolver(itemSchema),
    defaultValues: {
      name: item.name,
      description: item.description ?? '',
      category: item.category.slug,
      image_url: item.image_url ?? '',
      requires_approval: item.requires_approval,
    },
  });

  const save = useMutation({
    mutationFn: async (body: ItemInput) => {
      const { data, error, response } = await api.PATCH('/api/items/{item_id}', {
        params: { path: { item_id: item.id } },
        body,
      });
      if (!data) throw new ApiError(response.status, error);
      return data;
    },
    onSuccess: async (edited) => {
      await refreshAfterItemChange(queryClient, edited);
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
        <ItemFields form={form} />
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
