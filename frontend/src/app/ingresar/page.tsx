import type { Metadata } from 'next';
import { Suspense } from 'react';
import { AuthCard } from '@/components/auth/auth-card';
import { AuthSwitchLink } from '@/components/auth/auth-switch-link';
import { LoginForm } from '@/components/auth/login-form';

export const metadata: Metadata = { title: 'Ingresar · Préstamos en cadena' };

export default function LoginPage() {
  return (
    <AuthCard
      title="Ingresar"
      description="Volviste. Veamos quién tiene tus cosas."
      footer={
        <p>
          ¿No tenés cuenta?{' '}
          {/* Lee `?next=` de la URL, que solo se conoce al momento del request. */}
          <Suspense>
            <AuthSwitchLink href="/registro">Creá una</AuthSwitchLink>
          </Suspense>
        </p>
      }
    >
      {/* LoginForm lee `?next=` de la URL, que solo se conoce al momento del request. */}
      <Suspense>
        <LoginForm />
      </Suspense>
    </AuthCard>
  );
}
