'use client';

import Link from 'next/link';
import { useState } from 'react';
import { ApiError, HTTP_NOT_FOUND, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { ItemActions } from '@/components/transfers/item-actions';
import { Button } from '@/components/ui/button';
import { useSession } from '@/lib/auth/use-session';
import { whereText } from '@/lib/items/item';
import { useItem } from '@/lib/items/queries';
import { CustodyHistory } from './custody-history';
import { DeleteItemButton } from './delete-item-button';
import { ItemBadges } from './item-badges';
import { EditItemForm } from './edit-item-form';
import { ItemGroupSelect } from './item-group-select';
import { ItemImage } from './item-image';

const NOT_FOUND_MESSAGE = 'Ese objeto no existe (o no lo podés ver).';

/** Qué pasa con `consultar` (RN-13), dicho para el dueño o para un miembro. */
function approvalText(requiresApproval: boolean, isOwner: boolean) {
  if (!requiresApproval) return 'Se presta sin pedir aprobación.';
  return isOwner
    ? 'Pide tu aprobación antes de prestarse.'
    : 'Pide la aprobación del dueño antes de prestarse.';
}

/** La página de un objeto: el dueño lo administra; un miembro del grupo solo lo ve. */
export function ItemPage({ itemId }: { itemId: string }) {
  const { data: item, error, isPending } = useItem(itemId);
  const { data: me } = useSession();
  const [editing, setEditing] = useState(false);

  if (isPending) return <p className="text-muted-foreground">Buscando el objeto…</p>;
  if (error) {
    const notFound = error instanceof ApiError && error.status === HTTP_NOT_FOUND;
    return (
      <div className="flex flex-col items-start gap-3">
        <p role={notFound ? undefined : 'alert'}>
          {notFound ? NOT_FOUND_MESSAGE : UNEXPECTED_ERROR_MESSAGE}
        </p>
        <Link href="/objetos" className="underline underline-offset-4">
          Volver a tus objetos
        </Link>
      </div>
    );
  }
  const isOwner = me?.id === item.owner.id;
  const withOwner = item.state === 'available';

  if (editing) return <EditItemForm item={item} onDone={() => setEditing(false)} />;

  return (
    <div className="flex flex-col gap-8">
      <header className="flex gap-4">
        <ItemImage name={item.name} url={item.image_url} className="size-24 text-3xl" />
        <div className="flex flex-1 flex-col gap-2">
          <div className="flex items-start justify-between gap-4">
            <h1 className="text-3xl font-semibold tracking-tight">{item.name}</h1>
            {isOwner && (
              <Button variant="outline" size="sm" onClick={() => setEditing(true)}>
                Editar
              </Button>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <ItemBadges item={item} />
            <span>{item.category.name}</span>
            {whereText(item) && <span className="font-medium">{whereText(item)}</span>}
            {!isOwner && <span className="text-muted-foreground">De {item.owner.username}</span>}
            {!isOwner && item.group && (
              <span className="text-muted-foreground">En {item.group.name}</span>
            )}
          </div>
          {item.description && <p className="text-muted-foreground">{item.description}</p>}
          <p className="text-muted-foreground text-sm">
            {approvalText(item.requires_approval, isOwner)}
          </p>
        </div>
      </header>
      <ItemActions item={item} />
      {isOwner && (
        <section className="flex max-w-md flex-col gap-4">
          <ItemGroupSelect
            itemId={item.id}
            groupId={item.group?.id ?? null}
            withOwner={withOwner}
          />
          {!withOwner && (
            <p className="text-muted-foreground text-sm">
              Vas a poder cambiarlo de grupo o eliminarlo cuando vuelva a tus manos.
            </p>
          )}
          <DeleteItemButton itemId={item.id} name={item.name} withOwner={withOwner} />
        </section>
      )}
      {isOwner && <CustodyHistory itemId={item.id} ownerId={item.owner.id} />}
    </div>
  );
}
