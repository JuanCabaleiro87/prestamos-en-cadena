'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter, useSearchParams } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { api } from '@/api/client';
import {
  ApiError,
  HTTP_TOO_MANY_REQUESTS,
  HTTP_UNAUTHORIZED,
  TOO_MANY_REQUESTS_MESSAGE,
  UNEXPECTED_ERROR_MESSAGE,
} from '@/api/errors';
import { Button } from '@/components/ui/button';
import { FieldError, FieldGroup } from '@/components/ui/field';
import { type LoginInput, loginSchema } from '@/lib/auth/credentials';
import { safeNext } from '@/lib/auth/redirect';
import { SESSION_QUERY_KEY } from '@/lib/auth/use-session';
import { CredentialFields } from './credential-fields';

const ERROR_MESSAGES: Record<number, string> = {
  [HTTP_UNAUTHORIZED]: 'Usuario o contraseña incorrectos.',
  [HTTP_TOO_MANY_REQUESTS]: TOO_MANY_REQUESTS_MESSAGE,
};

async function logIn(body: LoginInput) {
  const { data, response } = await api.POST('/api/auth/login', { body });
  if (!data) throw new ApiError(response.status);
  return data;
}

/**
 * Formulario de ingreso: al entrar vuelve a la página de `next`, si es una ruta de este sitio.
 * Con credenciales incorrectas muestra un error general, sin decir cuál de los dos datos falló.
 */
export function LoginForm() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const next = safeNext(useSearchParams().get('next'));
  const form = useForm<LoginInput>({
    resolver: zodResolver(loginSchema),
    defaultValues: { username: '', password: '' },
  });
  const { errors } = form.formState;

  const signIn = useMutation({
    mutationFn: logIn,
    onSuccess: (user) => {
      queryClient.setQueryData(SESSION_QUERY_KEY, user);
      router.push(next);
      router.refresh();
    },
    onError: (error) => {
      const known = error instanceof ApiError ? ERROR_MESSAGES[error.status] : undefined;
      form.setError('root', { message: known ?? UNEXPECTED_ERROR_MESSAGE });
    },
  });

  return (
    <form noValidate onSubmit={form.handleSubmit((values) => signIn.mutate(values))}>
      <FieldGroup>
        <CredentialFields form={form} passwordAutoComplete="current-password" />
        <FieldError errors={[errors.root]} />
        <Button type="submit" disabled={signIn.isPending}>
          Ingresar
        </Button>
      </FieldGroup>
    </form>
  );
}
