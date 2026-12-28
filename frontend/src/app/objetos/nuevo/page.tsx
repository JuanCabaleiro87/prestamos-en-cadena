import type { Metadata } from 'next';
import { NewItemForm } from '@/components/items/new-item-form';

export const metadata: Metadata = { title: 'Objeto nuevo · Préstamos en cadena' };

export default function NewItemPage() {
  return (
    <main className="mx-auto flex w-full max-w-lg flex-1 flex-col gap-6 px-4 py-8">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-semibold tracking-tight">Objeto nuevo</h1>
        <p className="text-muted-foreground">
          Contá qué es y en qué categoría va. El grupo lo elegís después, en su página.
        </p>
      </div>
      <NewItemForm />
    </main>
  );
}
