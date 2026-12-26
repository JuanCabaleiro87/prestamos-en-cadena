import type { Metadata } from 'next';
import { GroupPage } from '@/components/groups/group-page';

export const metadata: Metadata = { title: 'Grupo · Préstamos en cadena' };

// En Next 16, `params` llega como una promesa (ver node_modules/next/dist/docs, dynamic-routes).
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-4 py-8">
      <GroupPage groupId={id} />
    </main>
  );
}
