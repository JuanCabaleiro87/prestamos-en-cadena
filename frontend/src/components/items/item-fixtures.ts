// Datos de prueba compartidos por los tests de objetos.

import type { components } from '@/api/schema';

export type ItemResponse = components['schemas']['ItemResponse'];

export const LUCIA = { id: '0193f0c6-7b3a-7000-8000-000000000002', username: 'lucia' };
export const MATI = { id: '0193f0c6-7b3a-7000-8000-000000000001', username: 'mati' };
export const ITEM_ID = '0193f0c6-7b3a-7000-8000-0000000000b1';
export const WORKSHOP = { id: '0193f0c6-7b3a-7000-8000-0000000000a1', name: 'Taller' };

export const CATEGORIES = [
  { slug: 'libros', name: 'Libros' },
  { slug: 'herramientas', name: 'Herramientas' },
  { slug: 'otra', name: 'Otra' },
];

/** Un objeto de lucia en el Taller. Si no se indica quién lo tiene, lo tiene su dueño.
 * Sin reclamo y sin acciones: cada test indica las que le corresponden a quien mira. */
export function anItem(overrides: Partial<ItemResponse> = {}): ItemResponse {
  return {
    id: ITEM_ID,
    name: 'Taladro',
    description: 'Con mecha de 8 mm',
    category: { slug: 'herramientas', name: 'Herramientas' },
    image_url: null,
    requires_approval: true,
    state: 'available',
    owner: LUCIA,
    holder: overrides.owner ?? LUCIA,
    group: WORKSHOP,
    created_at: '2026-12-28T10:00:00Z',
    reclaimed: false,
    actions: [],
    held_days: null,
    ...overrides,
  };
}
