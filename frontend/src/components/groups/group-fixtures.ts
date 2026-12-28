// Datos de prueba compartidos por los tests de la página del grupo.

export const MATI = { id: '0193f0c6-7b3a-7000-8000-000000000001', username: 'mati' };
export const LUCIA = { id: '0193f0c6-7b3a-7000-8000-000000000002', username: 'lucia' };
export const GROUP_ID = '0193f0c6-7b3a-7000-8000-0000000000a1';

export const groupDetail = {
  id: GROUP_ID,
  name: 'Taller',
  description: 'Herramientas del barrio' as string | null,
  admin_id: MATI.id,
  created_at: '2026-12-26T10:00:00Z',
  members: [
    { ...MATI, joined_at: '2026-12-26T10:00:00Z' },
    { ...LUCIA, joined_at: '2026-12-26T11:00:00Z' },
  ],
};
