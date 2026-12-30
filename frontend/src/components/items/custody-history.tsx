'use client';

import { UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { useCustody } from '@/lib/items/queries';

// La zona horaria de la app es fija: así una fecha se lee igual en cualquier navegador.
const DATE = new Intl.DateTimeFormat('es-AR', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'America/Argentina/Buenos_Aires',
});

const format = (iso: string) => DATE.format(new Date(iso));

function daysText(days: number) {
  if (days === 0) return 'menos de un día';
  return days === 1 ? '1 día' : `${days} días`;
}

/** La cadena de custodia de un objeto, que ve solo su dueño (RN-27, RN-29a): quién lo
 * tuvo, desde cuándo, hasta cuándo y cuántos días. */
export function CustodyHistory({ itemId, ownerId }: { itemId: string; ownerId: string }) {
  const { data: stretches, isPending, isError } = useCustody(itemId);

  return (
    <section className="flex flex-col gap-3">
      <h2 className="text-xl font-semibold tracking-tight">Historial</h2>
      {isPending && <p className="text-muted-foreground">Rastreando por dónde anduvo…</p>}
      {isError && (
        <p role="alert" className="text-destructive">
          {UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
      {stretches && (
        <ol className="flex flex-col divide-y rounded-lg border">
          {stretches.map((stretch) => (
            <li key={stretch.since} className="flex flex-wrap items-baseline gap-x-2 px-4 py-2">
              <span className="font-medium">
                {stretch.holder.id === ownerId ? 'vos' : stretch.holder.username}
              </span>
              <span className="text-muted-foreground text-sm">
                {stretch.until
                  ? `del ${format(stretch.since)} al ${format(stretch.until)}`
                  : `desde el ${format(stretch.since)}`}
                {' · '}
                {daysText(stretch.days)}
              </span>
              {stretch.until === null && (
                <span className="text-xs font-medium">lo tiene ahora</span>
              )}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
