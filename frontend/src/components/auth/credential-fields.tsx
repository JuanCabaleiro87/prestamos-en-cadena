import type { UseFormReturn } from 'react-hook-form';
import { Field, FieldError, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';

interface Credentials {
  username: string;
  password: string;
}

interface CredentialFieldsProps {
  form: UseFormReturn<Credentials>;
  /** Le dice al gestor de contraseñas si es una cuenta nueva o una existente. */
  passwordAutoComplete: 'new-password' | 'current-password';
}

/** Campos de usuario y contraseña, compartidos por el registro y el ingreso. */
export function CredentialFields({ form, passwordAutoComplete }: CredentialFieldsProps) {
  const { errors } = form.formState;
  return (
    <>
      <Field data-invalid={!!errors.username}>
        <FieldLabel htmlFor="username">Usuario</FieldLabel>
        <Input
          id="username"
          autoComplete="username"
          aria-invalid={!!errors.username}
          {...form.register('username')}
        />
        <FieldError errors={[errors.username]} />
      </Field>
      <Field data-invalid={!!errors.password}>
        <FieldLabel htmlFor="password">Contraseña</FieldLabel>
        <Input
          id="password"
          type="password"
          autoComplete={passwordAutoComplete}
          aria-invalid={!!errors.password}
          {...form.register('password')}
        />
        <FieldError errors={[errors.password]} />
      </Field>
    </>
  );
}
