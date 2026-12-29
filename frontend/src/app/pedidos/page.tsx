import type { Metadata } from 'next';
import { TransferList } from '@/components/transfers/transfer-list';

export const metadata: Metadata = { title: 'Pedidos · Préstamos en cadena' };

export default function TransfersPage() {
  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-semibold tracking-tight">Pedidos</h1>
      <TransferList />
    </main>
  );
}
