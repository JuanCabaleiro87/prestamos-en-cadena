import { z } from 'zod';
import { groupQueryKey } from '@/lib/groups/group';

// Las mismas reglas y mensajes que el dominio del backend (`domain/items.py`): acá solo
// evitan un viaje a la API. Si cambian allá, cambian acá.
export const ITEM_NAME_MIN = 2;
export const ITEM_NAME_MAX = 60;
export const ITEM_DESCRIPTION_MAX = 300;
export const IMAGE_URL_MAX = 500;

const NAME_MESSAGE = `El nombre del objeto tiene que tener entre ${ITEM_NAME_MIN} y ${ITEM_NAME_MAX} caracteres.`;
const DESCRIPTION_MESSAGE = `La descripción puede tener hasta ${ITEM_DESCRIPTION_MAX} caracteres.`;
const IMAGE_MESSAGE = `La imagen tiene que ser una dirección http o https de hasta ${IMAGE_URL_MAX} caracteres.`;

/** Una dirección http o https con host, como valida el backend. Vacía es "sin imagen". */
function isImageUrl(value: string) {
  if (!value) return true;
  if (value.length > IMAGE_URL_MAX || !URL.canParse(value)) return false;
  const url = new URL(value);
  return (url.protocol === 'http:' || url.protocol === 'https:') && url.hostname !== '';
}

export const itemSchema = z.object({
  name: z.string().trim().min(ITEM_NAME_MIN, NAME_MESSAGE).max(ITEM_NAME_MAX, NAME_MESSAGE),
  description: z.string().trim().max(ITEM_DESCRIPTION_MAX, DESCRIPTION_MESSAGE),
  category: z.string().min(1, 'Elegí una categoría.'),
  image_url: z.string().trim().refine(isImageUrl, IMAGE_MESSAGE),
  // `consultar` (RN-12): pedir mi aprobación antes de prestarlo.
  requires_approval: z.boolean(),
});

export type ItemInput = z.infer<typeof itemSchema>;

/** Clave de "mis objetos" en la caché de TanStack Query. */
export const MY_ITEMS_QUERY_KEY = ['items'] as const;

/** Clave del detalle de un objeto. */
export const itemQueryKey = (itemId: string) => ['items', itemId] as const;

/** Clave de la cadena de un objeto: cuelga de la del objeto, así se refresca con él. */
export const custodyQueryKey = (itemId: string) => [...itemQueryKey(itemId), 'custody'] as const;

/** Clave de los objetos de un grupo: cuelga de la del grupo, así se refresca con él. */
export const groupItemsQueryKey = (groupId: string) =>
  [...groupQueryKey(groupId), 'items'] as const;

/** Clave de las categorías, que no cambian. */
export const CATEGORIES_QUERY_KEY = ['categories'] as const;

/** Cómo se muestra el estado del objeto (RN-14). */
export const STATE_LABELS = {
  available: 'Disponible',
  lent: 'Prestado',
  in_transfer: 'En traspaso',
} as const;

type Holding = {
  owner: { id: string };
  holder: { id: string; username: string };
};

/** "Lo tiene mati" cuando el objeto no está con su dueño (RN-16); si no, nada. */
export function holderText(item: Holding) {
  return item.holder.id === item.owner.id ? null : `Lo tiene ${item.holder.username}`;
}

/** Desde cuántos días un objeto prestado empieza a dar que pensar. */
const ADOPTION_DAYS = 60;

type Held = {
  name: string;
  holder: { username: string };
  held_days?: number | null;
};

/** El contador de RN-29, con humor: "mati lleva 47 días con tu Taladro". La API manda
 * `held_days` solo al dueño y solo si el objeto no está en sus manos; si no, nada. */
export function heldText(item: Held) {
  const days = item.held_days;
  if (days === null || days === undefined) return null;
  const who = item.holder.username;
  if (days === 0) return `${who} lo tiene desde hoy`;
  const text = `${who} lleva ${days} ${days === 1 ? 'día' : 'días'} con tu ${item.name}`;
  return days >= ADOPTION_DAYS ? `${text}. ¿Lo estará cuidando o ya lo adoptó?` : text;
}

/** Dónde está el objeto, para mostrarlo junto a él: el contador si lo ve el dueño, si no
 * quién lo tiene (o nada, si está con su dueño). */
export function whereText(item: Holding & Held) {
  return heldText(item) ?? holderText(item);
}
