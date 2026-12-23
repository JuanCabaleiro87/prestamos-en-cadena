'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { Button } from '@/components/ui/button';
import { SESSION_QUERY_KEY, useSession } from '@/lib/auth/use-session';

async function logOut() {
  const { response } = await api.POST('/api/auth/logout');
  if (!response.ok) throw new ApiError(response.status);
}

/** Encabezado del sitio: el nombre de la app y, con la sesión iniciada, el usuario y "Salir". */
export function SiteHeader() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { data: user } = useSession();

  const signOut = useMutation({
    mutationFn: logOut,
    onSuccess: () => {
      queryClient.setQueryData(SESSION_QUERY_KEY, null);
      router.push('/ingresar');
      router.refresh();
    },
  });

  return (
    <header className="border-b">
      <nav className="mx-auto flex max-w-4xl items-center justify-between gap-4 p-4">
        <Link href="/" className="font-semibold">
          Préstamos en cadena
        </Link>
        {user && (
          <div className="flex items-center gap-3 text-sm">
            <span className="text-muted-foreground">{user.username}</span>
            <Button
              variant="outline"
              size="sm"
              disabled={signOut.isPending}
              onClick={() => signOut.mutate()}
            >
              Salir
            </Button>
          </div>
        )}
      </nav>
    </header>
  );
}
