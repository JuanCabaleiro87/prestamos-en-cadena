'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { api } from '@/api/client';
import { ApiError, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { Button } from '@/components/ui/button';
import { useSession } from '@/lib/auth/use-session';
import { useMyTransfers } from '@/lib/transfers/queries';
import {
  refreshAfterTransferChange,
  type Transfer,
  type TransferAction,
} from '@/lib/transfers/transfer';

const ACTION_PATHS = {
  approve: '/api/transfers/{transfer_id}/approve',
  reject: '/api/transfers/{transfer_id}/reject',
  confirm: '/api/transfers/{transfer_id}/confirm',
  cancel: '/api/transfers/{transfer_id}/cancel',
} as const;

async function act({ id, action }: { id: string; action: TransferAction }) {
  const { data, error, response } = await api.POST(ACTION_PATHS[action], {
    params: { path: { transfer_id: id } },
  });
  if (!data) throw new ApiError(response.status, error);
  return data;
}

/** Qué pasa, contado desde el lugar de quien mira: quien pidió, quien lo tiene o el dueño.
 * En una devolución, quien recibe (`requester`) es el dueño. */
function summary(transfer: Transfer, me: string | undefined) {
  const item = (
    <Link
      href={`/objetos/${transfer.item.id}`}
      className="font-medium underline-offset-4 hover:underline"
    >
      {transfer.item.name}
    </Link>
  );
  if (transfer.kind === 'return') {
    return transfer.holder.id === me ? (
      <>
        Le estás devolviendo {item} a {transfer.owner.username}
      </>
    ) : (
      <>
        {transfer.holder.username} te está devolviendo {item}
      </>
    );
  }
  if (transfer.requester.id === me) {
    return (
      <>
        Pediste {item} a {transfer.holder.username}
      </>
    );
  }
  if (transfer.holder.id === me) {
    return (
      <>
        {transfer.requester.username} te pidió {item}
      </>
    );
  }
  return (
    <>
      {transfer.requester.username} le pidió tu {item} a {transfer.holder.username}
    </>
  );
}

/** En qué etapa está: qué respuestas faltan, o que falta confirmar la entrega. */
function stage(transfer: Transfer, me: string | undefined) {
  if (transfer.kind === 'return') {
    return transfer.requester.id === me
      ? 'Cuando lo tengas en tus manos, confirmá que lo recibiste.'
      : `Falta que ${transfer.requester.username} confirme que lo recibió.`;
  }
  if (transfer.status === 'approved') {
    return transfer.requester.id === me
      ? 'Aprobado: cuando lo tengas en tus manos, confirmá que lo recibiste.'
      : `Aprobado: falta que ${transfer.requester.username} confirme que lo recibió.`;
  }
  const missing = [
    !transfer.holder_approved && transfer.holder,
    transfer.needs_owner_approval && !transfer.owner_approved && transfer.owner,
  ].filter((person) => person !== false);
  const others = missing.filter((person) => person.id !== me).map((person) => person.username);
  const mine = missing.some((person) => person.id === me);
  if (others.length === 0) return 'Falta tu respuesta.';
  const named = `Falta la respuesta de ${others.join(' y de ')}`;
  return mine ? `${named} y la tuya.` : `${named}.`;
}

/** Los textos para cancelar: una devolución se cancela y el objeto se queda donde está. */
function cancelTexts(transfer: Transfer, me: string | undefined) {
  const name = transfer.item.name;
  if (transfer.kind !== 'return') {
    return {
      trigger: 'Cancelar el traspaso',
      title: `¿Cancelar el traspaso de ${name}?`,
      description: 'El objeto vuelve a quedar con quien lo tenía, como si nada.',
    };
  }
  const holder = transfer.holder.id === me ? 'vos' : transfer.holder.username;
  return {
    trigger: 'Cancelar la devolución',
    title: `¿Cancelar la devolución de ${name}?`,
    description: `El objeto sigue con ${holder}, como si nada.`,
  };
}

function TransferCard({ transfer, me }: { transfer: Transfer; me: string | undefined }) {
  const queryClient = useQueryClient();
  const action = useMutation({
    mutationFn: act,
    onSettled: () => refreshAfterTransferChange(queryClient),
  });
  const detail = action.error instanceof ApiError ? action.error.detail : undefined;
  const run = (name: TransferAction) => action.mutate({ id: transfer.id, action: name });
  const can = (name: TransferAction) => transfer.actions.includes(name);
  const busy = action.isPending;

  return (
    <li className="flex flex-col gap-3 px-4 py-3">
      <p>{summary(transfer, me)}</p>
      <p className="text-muted-foreground text-sm">{stage(transfer, me)}</p>
      <div className="flex flex-wrap gap-2">
        {can('approve') && (
          <Button size="sm" disabled={busy} onClick={() => run('approve')}>
            Aprobar
          </Button>
        )}
        {can('confirm') && (
          <Button size="sm" disabled={busy} onClick={() => run('confirm')}>
            Ya lo recibí
          </Button>
        )}
        {can('reject') && (
          <ConfirmDialog
            trigger="Rechazar"
            title={`¿Rechazar el pedido de ${transfer.item.name}?`}
            description="El pedido se cae y el objeto se queda donde está."
            confirm="Sí, rechazar"
            disabled={busy}
            onConfirm={() => run('reject')}
          />
        )}
        {can('cancel') && (
          <ConfirmDialog
            {...cancelTexts(transfer, me)}
            confirm="Sí, cancelar"
            disabled={busy}
            onConfirm={() => run('cancel')}
          />
        )}
      </div>
      {action.isError && (
        <p role="alert" className="text-destructive text-sm">
          {detail ?? UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
    </li>
  );
}

/** Mis traspasos en curso, cada uno con lo que puedo hacer en él. */
export function TransferList() {
  const { data: transfers, isPending, isError } = useMyTransfers();
  const { data: me } = useSession();

  if (isPending) return <p className="text-muted-foreground">Buscando tus pedidos…</p>;
  if (isError) return <p role="alert">{UNEXPECTED_ERROR_MESSAGE}</p>;
  if (transfers.length === 0) {
    return (
      <p className="text-muted-foreground">
        No tenés pedidos en curso. Todo en su lugar (o al menos, en el de alguien).
      </p>
    );
  }
  return (
    <ul className="flex flex-col divide-y rounded-lg border">
      {transfers.map((transfer) => (
        <TransferCard key={transfer.id} transfer={transfer} me={me?.id} />
      ))}
    </ul>
  );
}
