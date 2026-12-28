'use client';

import Link from 'next/link';
import { useState } from 'react';
import { ApiError, HTTP_NOT_FOUND, UNEXPECTED_ERROR_MESSAGE } from '@/api/errors';
import { Badge } from '@/components/ui/badge';
import { GroupItems } from '@/components/items/group-items';
import { Button } from '@/components/ui/button';
import { useSession } from '@/lib/auth/use-session';
import { useGroup } from '@/lib/groups/queries';
import { EditGroupForm } from './edit-group-form';
import { InviteSection } from './invite-section';
import { LeaveGroupButton } from './leave-group-button';
import { RemoveMemberButton } from './remove-member-button';

const NOT_FOUND_MESSAGE = 'Ese grupo no existe (o no sos parte).';

/** La página de un grupo: sus miembros y lo que cada uno puede hacer según su rol. */
export function GroupPage({ groupId }: { groupId: string }) {
  const { data: group, error, isPending } = useGroup(groupId);
  const { data: me } = useSession();
  const [editing, setEditing] = useState(false);

  if (isPending) return <p className="text-muted-foreground">Abriendo el grupo…</p>;
  if (error) {
    const notFound = error instanceof ApiError && error.status === HTTP_NOT_FOUND;
    return (
      <div className="flex flex-col items-start gap-3">
        <p role={notFound ? undefined : 'alert'}>
          {notFound ? NOT_FOUND_MESSAGE : UNEXPECTED_ERROR_MESSAGE}
        </p>
        <Link href="/" className="underline underline-offset-4">
          Volver a tus grupos
        </Link>
      </div>
    );
  }
  const isAdmin = me?.id === group.admin_id;

  return (
    <div className="flex flex-col gap-8">
      {editing ? (
        <EditGroupForm
          groupId={group.id}
          name={group.name}
          description={group.description}
          onDone={() => setEditing(false)}
        />
      ) : (
        <header className="flex flex-col gap-2">
          <div className="flex items-center justify-between gap-4">
            <h1 className="text-3xl font-semibold tracking-tight">{group.name}</h1>
            {isAdmin && (
              <Button variant="outline" size="sm" onClick={() => setEditing(true)}>
                Editar
              </Button>
            )}
          </div>
          {group.description && <p className="text-muted-foreground">{group.description}</p>}
        </header>
      )}
      <section className="flex flex-col gap-3">
        <h2 className="text-lg font-medium">Miembros</h2>
        <ul className="flex flex-col divide-y rounded-lg border">
          {group.members.map((member) => (
            <li key={member.id} className="flex items-center justify-between gap-2 px-4 py-3">
              <span className="flex items-center gap-2">
                {member.username}
                {member.id === group.admin_id && <Badge variant="secondary">Administra</Badge>}
              </span>
              {isAdmin && member.id !== group.admin_id && (
                <RemoveMemberButton
                  groupId={group.id}
                  userId={member.id}
                  username={member.username}
                />
              )}
            </li>
          ))}
        </ul>
      </section>
      <GroupItems groupId={group.id} />
      {isAdmin ? (
        <InviteSection groupId={group.id} />
      ) : (
        <LeaveGroupButton groupId={group.id} groupName={group.name} />
      )}
    </div>
  );
}
