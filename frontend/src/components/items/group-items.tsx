'use client';

import Link from 'next/link';
import { UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Badge } from '@/components/ui/badge';
import { holderText, STATE_LABELS } from '@/lib/items/item';
import { useGroupItems } from '@/lib/items/queries';
import { ItemImage } from './item-image';

/** Los objetos del grupo, de todos sus miembros (RN-16). */
export function GroupItems({ groupId }: { groupId: string }) {
  const { data: items, isPending, isError } = useGroupItems(groupId);

  return (
    <section className="flex flex-col gap-3">
      <h2 className="text-lg font-medium">Objetos del grupo</h2>
      {isPending && <p className="text-muted-foreground">Juntando los objetos…</p>}
      {isError && (
        <p role="alert" className="text-destructive">
          {UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
      {items?.length === 0 && (
        <p className="text-muted-foreground">
          Todavía nadie cargó objetos en el grupo. Desde “Mis objetos” podés sumar los tuyos.
        </p>
      )}
      {items && items.length > 0 && (
        <ul className="grid gap-3 sm:grid-cols-2">
          {items.map((item) => (
            <li key={item.id}>
              <Link
                href={`/objetos/${item.id}`}
                className="hover:bg-muted flex gap-3 rounded-lg border p-3 transition-colors"
              >
                <ItemImage name={item.name} url={item.image_url} className="size-14 text-lg" />
                <span className="flex flex-1 flex-col gap-1">
                  <span className="flex items-center justify-between gap-2 font-medium">
                    {item.name}
                    <Badge variant="secondary">{STATE_LABELS[item.state]}</Badge>
                  </span>
                  <span className="text-muted-foreground text-sm">{item.category.name}</span>
                  <span className="text-muted-foreground text-xs">De {item.owner.username}</span>
                  {holderText(item) && <span className="text-xs">{holderText(item)}</span>}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
