import { Badge } from '@/components/ui/badge';
import { STATE_LABELS } from '@/lib/items/item';

type Badged = {
  state: keyof typeof STATE_LABELS;
  reclaimed: boolean;
};

/** El estado del objeto (RN-14) y, si su dueño lo reclamó, la marca de RN-15. */
export function ItemBadges({ item }: { item: Badged }) {
  return (
    <span className="flex items-center gap-1">
      <Badge variant="secondary">{STATE_LABELS[item.state]}</Badge>
      {item.reclaimed && <Badge variant="destructive">Reclamado</Badge>}
    </span>
  );
}
