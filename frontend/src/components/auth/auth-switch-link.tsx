'use client';

import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import type { ReactNode } from 'react';

/**
 * Enlace entre las pantallas de ingreso y registro. Conserva `?next=`: quien llegó para volver
 * a una página vuelve ahí aunque se registre en vez de ingresar. El destino se valida al usarlo.
 */
export function AuthSwitchLink({ href, children }: { href: string; children: ReactNode }) {
  const next = useSearchParams().get('next');
  const target = next ? `${href}?${new URLSearchParams({ next }).toString()}` : href;
  return (
    <Link href={target} className="text-foreground underline underline-offset-4">
      {children}
    </Link>
  );
}
