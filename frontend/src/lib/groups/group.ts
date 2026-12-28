import { z } from 'zod';

// Las mismas reglas y mensajes que el dominio del backend (`domain/groups.py`): acá solo
// evitan un viaje a la API. Si cambian allá, cambian acá.
export const GROUP_NAME_MIN = 3;
export const GROUP_NAME_MAX = 50;
export const GROUP_DESCRIPTION_MAX = 300;
// La búsqueda de usuarios para invitar pide al menos 2 letras, como el backend.
export const CANDIDATE_SEARCH_MIN = 2;

const NAME_MESSAGE = `El nombre del grupo tiene que tener entre ${GROUP_NAME_MIN} y ${GROUP_NAME_MAX} caracteres.`;
const DESCRIPTION_MESSAGE = `La descripción puede tener hasta ${GROUP_DESCRIPTION_MAX} caracteres.`;

export const groupSchema = z.object({
  name: z.string().trim().min(GROUP_NAME_MIN, NAME_MESSAGE).max(GROUP_NAME_MAX, NAME_MESSAGE),
  description: z.string().trim().max(GROUP_DESCRIPTION_MAX, DESCRIPTION_MESSAGE),
});

export type GroupInput = z.infer<typeof groupSchema>;

/** Clave de "mis grupos" en la caché de TanStack Query. */
export const MY_GROUPS_QUERY_KEY = ['groups'] as const;

/** Clave del detalle de un grupo en la caché. Sus búsquedas e invitaciones cuelgan de ella. */
export const groupQueryKey = (groupId: string) => ['groups', groupId] as const;

/** Clave de las invitaciones que recibí. */
export const MY_INVITATIONS_QUERY_KEY = ['invitations'] as const;
