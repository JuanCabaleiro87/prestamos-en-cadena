// Datos de prueba compartidos por los tests de pedidos.

import { LUCIA, MATI } from '@/components/items/item-fixtures';
import type { Transfer } from '@/lib/transfers/transfer';

export const ANA = { id: '0193f0c6-7b3a-7000-8000-000000000003', username: 'ana' };
export const TRANSFER_ID = '0193f0c6-7b3a-7000-8000-0000000000c1';
export const CATAN = { id: '0193f0c6-7b3a-7000-8000-0000000000b3', name: 'Catán' };

/** Mati le pide a lucia su Catán, que lucia tiene: pendiente de la respuesta de lucia. */
export function aTransfer(overrides: Partial<Transfer> = {}): Transfer {
  return {
    id: TRANSFER_ID,
    kind: 'request',
    item: CATAN,
    requester: MATI,
    holder: LUCIA,
    owner: LUCIA,
    status: 'pending',
    needs_owner_approval: false,
    holder_approved: false,
    owner_approved: false,
    created_at: '2026-12-29T10:00:00Z',
    actions: ['approve', 'reject', 'cancel'],
    ...overrides,
  };
}

/** Mati le devuelve a lucia su Catán: aprobada desde que nace, falta que lucia confirme. */
export function aReturn(overrides: Partial<Transfer> = {}): Transfer {
  return aTransfer({
    kind: 'return',
    requester: LUCIA,
    holder: MATI,
    status: 'approved',
    holder_approved: true,
    actions: ['confirm', 'cancel'],
    ...overrides,
  });
}
