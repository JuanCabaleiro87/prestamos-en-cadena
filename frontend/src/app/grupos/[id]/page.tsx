import type { Metadata } from 'next';
import { Suspense } from 'react';
import { GroupPage } from '@/components/groups/group-page';

export const metadata: Metadata = { title: 'Grupo · Préstamos en cadena' };

type Params = Promise<{ id: string }>;

// Con Cache Components, leer `params` fuera de un <Suspense> impide prerenderizar la ruta
// (ver node_modules/next/dist/docs/messages/blocking-prerender-runtime.md). Por eso la
// página es un marco estático y el id se lee adentro del límite.
export default function Page({ params }: { params: Params }) {
  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-4 py-8">
      <Suspense fallback={<p className="text-muted-foreground">Abriendo el grupo…</p>}>
        <GroupFromParams params={params} />
      </Suspense>
    </main>
  );
}

async function GroupFromParams({ params }: { params: Params }) {
  const { id } = await params;
  return <GroupPage groupId={id} />;
}
