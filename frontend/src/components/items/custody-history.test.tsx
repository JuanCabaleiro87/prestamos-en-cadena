import { screen, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { CustodyHistory } from './custody-history';
import { ITEM_ID, LUCIA, MATI } from './item-fixtures';

const ANA = { id: '0193f0c6-7b3a-7000-8000-000000000003', username: 'ana' };

describe('CustodyHistory', () => {
  it('muestra cada tramo con su persona, sus fechas y sus días', async () => {
    server.use(
      http.get(`/api/items/${ITEM_ID}/custody`, () =>
        HttpResponse.json([
          { holder: ANA, since: '2026-11-12T15:00:00Z', until: null, days: 47 },
          { holder: MATI, since: '2026-11-03T15:00:00Z', until: '2026-11-12T15:00:00Z', days: 9 },
          { holder: LUCIA, since: '2026-11-01T15:00:00Z', until: '2026-11-03T15:00:00Z', days: 2 },
        ]),
      ),
    );
    renderWithProviders(<CustodyHistory itemId={ITEM_ID} ownerId={LUCIA.id} />);

    expect(await screen.findByRole('heading', { name: 'Historial' })).toBeInTheDocument();
    const [current, previous, first] = await screen.findAllByRole('listitem');
    expect(current).toHaveTextContent('ana');
    expect(current).toHaveTextContent('desde el 12 de nov de 2026');
    expect(current).toHaveTextContent('47 días');
    expect(within(current).getByText('lo tiene ahora')).toBeInTheDocument();
    expect(previous).toHaveTextContent('mati');
    expect(previous).toHaveTextContent('del 3 de nov de 2026 al 12 de nov de 2026');
    expect(previous).toHaveTextContent('9 días');
    expect(previous).not.toHaveTextContent('lo tiene ahora');
    expect(first).toHaveTextContent('vos');
    expect(first).toHaveTextContent('2 días');
  });

  it('un tramo de menos de un día dice "menos de un día"', async () => {
    server.use(
      http.get(`/api/items/${ITEM_ID}/custody`, () =>
        HttpResponse.json([{ holder: LUCIA, since: '2026-12-29T10:00:00Z', until: null, days: 0 }]),
      ),
    );
    renderWithProviders(<CustodyHistory itemId={ITEM_ID} ownerId={LUCIA.id} />);

    expect(await screen.findByRole('listitem')).toHaveTextContent('menos de un día');
  });
});
