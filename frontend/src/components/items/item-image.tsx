'use client';

import { useState } from 'react';
import { cn } from 'cn';

interface ItemImageProps {
  name: string;
  url: string | null;
  className?: string;
}

/** La foto del objeto, o un recuadro con su inicial si no tiene o no carga. */
export function ItemImage({ name, url, className }: ItemImageProps) {
  const [failed, setFailed] = useState(false);
  const box = cn('bg-muted shrink-0 overflow-hidden rounded-md', className);

  if (!url || failed) {
    return (
      <div
        aria-hidden="true"
        className={cn(box, 'text-muted-foreground flex items-center justify-center font-medium')}
      >
        {name.charAt(0).toUpperCase()}
      </div>
    );
  }
  return (
    // Una URL de cualquier dominio (la carga el usuario): next/image exigiría declarar cada
    // dominio en remotePatterns. Sin referrer, el sitio de la foto no sabe desde qué página
    // se la mira.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={url}
      alt={name}
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
      className={cn(box, 'object-cover')}
    />
  );
}
