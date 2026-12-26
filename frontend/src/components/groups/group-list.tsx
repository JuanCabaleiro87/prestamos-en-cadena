'use client';

import Link from 'next/link';
import { UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Badge } from '@/components/ui/badge';
import { buttonVariants } from '@/components/ui/button';
import { useMyGroups } from '@/lib/groups/queries';

const membersLabel = (count: number) => (count === 1 ? '1 miembro' : `${count} miembros`);

/** Mis grupos, con el acceso para crear uno nuevo. */
export function GroupList() {
  const { data: groups, isPending, isError } = useMyGroups();

  return (
    <section className="flex flex-col gap-6">
      <div>
        <Link href="/grupos/nuevo" className={buttonVariants()}>
          Crear grupo
        </Link>
      </div>
      {isPending && <p className="text-muted-foreground">Buscando tus grupos…</p>}
      {isError && (
        <p role="alert" className="text-destructive">
          {UNEXPECTED_ERROR_MESSAGE}
        </p>
      )}
      {groups?.length === 0 && (
        <p className="text-muted-foreground">
          Todavía no tenés grupos. Armá uno con tu gente y empezá a prestar (y a perder de vista)
          tus cosas.
        </p>
      )}
      {groups && groups.length > 0 && (
        <ul className="grid gap-3 sm:grid-cols-2">
          {groups.map((group) => (
            <li key={group.id}>
              <Link
                href={`/grupos/${group.id}`}
                className="hover:bg-muted flex flex-col gap-1 rounded-lg border p-4 transition-colors"
              >
                <span className="flex items-center justify-between gap-2 font-medium">
                  {group.name}
                  {group.is_admin && <Badge variant="secondary">Administrás</Badge>}
                </span>
                {group.description && (
                  <span className="text-muted-foreground text-sm">{group.description}</span>
                )}
                <span className="text-muted-foreground text-xs">
                  {membersLabel(group.member_count)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
