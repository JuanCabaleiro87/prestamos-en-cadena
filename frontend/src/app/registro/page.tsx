import type { Metadata } from 'next';
import { Suspense } from 'react';
import { AuthCard } from '@/components/auth/auth-card';
import { AuthSwitchLink } from '@/components/auth/auth-switch-link';
import { RegisterForm } from '@/components/auth/register-form';

export const metadata: Metadata = { title: 'Crear cuenta · Préstamos en cadena' };

export default function RegisterPage() {
  return (
    <AuthCard
      title="Crear cuenta"
      description="Una cuenta y listo: después armás tus grupos y prestás sin perderle el rastro a nada."
      footer={
        <p>
          ¿Ya tenés cuenta?{' '}
          {/* Lee `?next=` de la URL, que solo se conoce al momento del request. */}
          <Suspense>
            <AuthSwitchLink href="/ingresar">Ingresá</AuthSwitchLink>
          </Suspense>
        </p>
      }
    >
      {/* RegisterForm lee `?next=` de la URL, que solo se conoce al momento del request. */}
      <Suspense>
        <RegisterForm />
      </Suspense>
    </AuthCard>
  );
}
