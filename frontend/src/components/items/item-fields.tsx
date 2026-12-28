'use client';

import { Controller, type UseFormReturn } from 'react-hook-form';
import { Checkbox } from '@/components/ui/checkbox';
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select';
import { Textarea } from '@/components/ui/textarea';
import type { ItemInput } from '@/lib/items/item';
import { useCategories } from '@/lib/items/queries';

/** Los datos del objeto, compartidos por el alta y la edición. */
export function ItemFields({ form }: { form: UseFormReturn<ItemInput> }) {
  const { errors } = form.formState;
  const { data: categories } = useCategories();

  return (
    <>
      <Field data-invalid={!!errors.name}>
        <FieldLabel htmlFor="item-name">Nombre</FieldLabel>
        <Input id="item-name" aria-invalid={!!errors.name} {...form.register('name')} />
        <FieldError errors={[errors.name]} />
      </Field>
      <Field data-invalid={!!errors.category}>
        <FieldLabel htmlFor="item-category">Categoría</FieldLabel>
        <NativeSelect
          id="item-category"
          className="w-full"
          aria-invalid={!!errors.category}
          {...form.register('category')}
        >
          <NativeSelectOption value="">Elegí una categoría</NativeSelectOption>
          {categories?.map((category) => (
            <NativeSelectOption key={category.slug} value={category.slug}>
              {category.name}
            </NativeSelectOption>
          ))}
        </NativeSelect>
        <FieldError errors={[errors.category]} />
      </Field>
      <Field data-invalid={!!errors.description}>
        <FieldLabel htmlFor="item-description">Descripción (opcional)</FieldLabel>
        <Textarea
          id="item-description"
          aria-invalid={!!errors.description}
          {...form.register('description')}
        />
        <FieldError errors={[errors.description]} />
      </Field>
      <Field data-invalid={!!errors.image_url}>
        <FieldLabel htmlFor="item-image">Imagen (opcional)</FieldLabel>
        <Input
          id="item-image"
          type="url"
          placeholder="https://…"
          aria-invalid={!!errors.image_url}
          {...form.register('image_url')}
        />
        <FieldDescription>La dirección de una foto que ya esté en internet.</FieldDescription>
        <FieldError errors={[errors.image_url]} />
      </Field>
      <Controller
        control={form.control}
        name="requires_approval"
        render={({ field }) => (
          <Field orientation="horizontal">
            <Checkbox
              id="item-requires-approval"
              checked={field.value}
              onCheckedChange={field.onChange}
            />
            <FieldLabel htmlFor="item-requires-approval">
              Pedir mi aprobación antes de prestarlo
            </FieldLabel>
          </Field>
        )}
      />
    </>
  );
}
