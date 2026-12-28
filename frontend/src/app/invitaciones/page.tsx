import type { Metadata } from 'next';
import { InvitationList } from '@/components/invitations/invitation-list';

export const metadata: Metadata = { title: 'Invitaciones · Préstamos en cadena' };

export default function InvitationsPage() {
  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-semibold tracking-tight">Invitaciones</h1>
      <InvitationList />
    </main>
  );
}
