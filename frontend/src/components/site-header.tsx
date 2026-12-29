'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { api } from '@/api/client';
import { ApiError } from '@/api/errors';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { SESSION_QUERY_KEY, useSession } from '@/lib/auth/use-session';
import { useMyInvitations } from '@/lib/invitations/queries';
import { useMyTransfers } from '@/lib/transfers/queries';

async function logOut() {
  const { response } = await api.POST('/api/auth/logout');
  if (!response.ok) throw new ApiError(response.status);
}

/** Nombre accesible del enlace: con la cantidad, si hay invitaciones pendientes. */
function pendingLabel(count: number) {
  if (count === 0) return undefined;
  return `Invitaciones (${count} ${count === 1 ? 'pendiente' : 'pendientes'})`;
}

/** Las acciones que esperan algo de mí: responder un pedido o confirmar que lo recibí. */
const AWAITING_ME = new Set(['approve', 'reject', 'confirm']);

function awaitingLabel(count: number) {
  if (count === 0) return undefined;
  return `Pedidos (${count} ${count === 1 ? 'espera' : 'esperan'} tu respuesta)`;
}

/** Encabezado del sitio: el nombre de la app y, con la sesión iniciada, el usuario y "Salir". */
export function SiteHeader() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { data: user } = useSession();
  const { data: invitations } = useMyInvitations({ enabled: !!user });
  const pendingCount = invitations?.length ?? 0;
  const { data: transfers } = useMyTransfers({ enabled: !!user });
  const awaitingCount =
    transfers?.filter((transfer) => transfer.actions.some((a) => AWAITING_ME.has(a))).length ?? 0;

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
            <Link href="/objetos">Mis objetos</Link>
            <Link
              href="/pedidos"
              className="flex items-center gap-1.5"
              aria-label={awaitingLabel(awaitingCount)}
            >
              Pedidos
              {awaitingCount > 0 && <Badge>{awaitingCount}</Badge>}
            </Link>
            <Link
              href="/invitaciones"
              className="flex items-center gap-1.5"
              aria-label={pendingLabel(pendingCount)}
            >
              Invitaciones
              {pendingCount > 0 && <Badge>{pendingCount}</Badge>}
            </Link>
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
