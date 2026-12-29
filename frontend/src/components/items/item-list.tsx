'use client';

import Link from 'next/link';
import { UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Badge } from '@/components/ui/badge';
import { buttonVariants } from '@/components/ui/button';
import { holderText, STATE_LABELS } from '@/lib/items/item';
import { useMyItems } from '@/lib/items/queries';

/** Mis objetos, con el acceso para cargar uno nuevo. */
export function ItemList() {
  const { data: items, isPending, isError } = useMyItems();

  return (
    <section className="flex flex-col gap-6">
      <div>
        <Link href="/objetos/nuevo" className={buttonVariants()}>
          Cargar un objeto
        </Link>
      </div>
      {isPending && <p className="text-muted-foreground">Revisando tus cosas…</p>}
      {isError && (
        <p role="alert" className="text-destructive">
          {UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
      {items?.length === 0 && (
        <p className="text-muted-foreground">
          Todavía no cargaste objetos. ¿Ese taladro que usás una vez por año? Buen candidato.
        </p>
      )}
      {items && items.length > 0 && (
        <ul className="grid gap-3 sm:grid-cols-2">
          {items.map((item) => (
            <li key={item.id}>
              <Link
                href={`/objetos/${item.id}`}
                className="hover:bg-muted flex flex-col gap-1 rounded-lg border p-4 transition-colors"
              >
                <span className="flex items-center justify-between gap-2 font-medium">
                  {item.name}
                  <Badge variant="secondary">{STATE_LABELS[item.state]}</Badge>
                </span>
                <span className="text-muted-foreground text-sm">{item.category.name}</span>
                <span className="text-muted-foreground text-xs">
                  {item.group ? `En ${item.group.name}` : 'Sin grupo'}
                </span>
                {holderText(item) && <span className="text-sm">{holderText(item)}</span>}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
