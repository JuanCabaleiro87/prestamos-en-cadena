import type { UseFormReturn } from 'react-hook-form';
import { Field, FieldError, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import type { GroupInput } from '@/lib/groups/group';

/** Nombre y descripción del grupo, compartidos por el alta y la edición. */
export function GroupFields({ form }: { form: UseFormReturn<GroupInput> }) {
  const { errors } = form.formState;
  return (
    <>
      <Field data-invalid={!!errors.name}>
        <FieldLabel htmlFor="group-name">Nombre</FieldLabel>
        <Input id="group-name" aria-invalid={!!errors.name} {...form.register('name')} />
        <FieldError errors={[errors.name]} />
      </Field>
      <Field data-invalid={!!errors.description}>
        <FieldLabel htmlFor="group-description">Descripción (opcional)</FieldLabel>
        <Textarea
          id="group-description"
          aria-invalid={!!errors.description}
          {...form.register('description')}
        />
        <FieldError errors={[errors.description]} />
      </Field>
    </>
  );
}
