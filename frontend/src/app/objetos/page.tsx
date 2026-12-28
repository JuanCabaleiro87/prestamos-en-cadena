import type { Metadata } from 'next';
import { ItemList } from '@/components/items/item-list';

export const metadata: Metadata = { title: 'Mis objetos · Préstamos en cadena' };

export default function MyItemsPage() {
  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-semibold tracking-tight">Mis objetos</h1>
      <ItemList />
    </main>
  );
}
