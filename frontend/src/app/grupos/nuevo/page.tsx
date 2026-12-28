import type { Metadata } from 'next';
import { NewGroupForm } from '@/components/groups/new-group-form';

export const metadata: Metadata = { title: 'Grupo nuevo · Préstamos en cadena' };

export default function NewGroupPage() {
  return (
    <main className="mx-auto flex w-full max-w-lg flex-1 flex-col gap-6 px-4 py-8">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-semibold tracking-tight">Grupo nuevo</h1>
        <p className="text-muted-foreground">
          Ponele un nombre que todos reconozcan. Después invitás a tu gente.
        </p>
      </div>
      <NewGroupForm />
    </main>
  );
}
