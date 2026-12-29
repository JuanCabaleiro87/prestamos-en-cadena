import { fireEvent, screen, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { GroupItems } from './group-items';
import { anItem, ITEM_ID, MATI, WORKSHOP } from './item-fixtures';

const BOOK_ID = '0193f0c6-7b3a-7000-8000-0000000000b2';

const respondWith = (body: object) =>
  server.use(http.get(`/api/groups/${WORKSHOP.id}/items`, () => HttpResponse.json(body)));

describe('GroupItems', () => {
  it('muestra cada objeto con su imagen, su categoría, su dueño y su estado', async () => {
    respondWith([
      anItem({
        id: BOOK_ID,
        name: 'Rayuela',
        category: { slug: 'libros', name: 'Libros' },
        owner: MATI,
        image_url: 'https://example.com/rayuela.jpg',
      }),
      anItem(),
    ]);
    renderWithProviders(<GroupItems groupId={WORKSHOP.id} />);

    const book = await screen.findByRole('link', { name: /Rayuela/ });
    expect(book).toHaveAttribute('href', `/objetos/${BOOK_ID}`);
    expect(within(book).getByRole('img', { name: 'Rayuela' })).toHaveAttribute(
      'src',
      'https://example.com/rayuela.jpg',
    );
    expect(within(book).getByText('Libros')).toBeInTheDocument();
    expect(within(book).getByText('De mati')).toBeInTheDocument();

    const drill = screen.getByRole('link', { name: /Taladro/ });
    expect(drill).toHaveAttribute('href', `/objetos/${ITEM_ID}`);
    expect(within(drill).getByText('De lucia')).toBeInTheDocument();
    expect(within(drill).getByText('Disponible')).toBeInTheDocument();
    expect(within(drill).queryByRole('img')).not.toBeInTheDocument();
  });

  it('dice quién tiene ahora un objeto prestado', async () => {
    respondWith([anItem({ state: 'lent', holder: MATI })]);
    renderWithProviders(<GroupItems groupId={WORKSHOP.id} />);

    const drill = await screen.findByRole('link', { name: /Taladro/ });
    expect(within(drill).getByText('De lucia')).toBeInTheDocument();
    expect(within(drill).getByText('Lo tiene mati')).toBeInTheDocument();
  });

  it('marca los objetos reclamados, junto a quién los tiene', async () => {
    respondWith([
      anItem({ state: 'lent', holder: MATI, reclaimed: true }),
      anItem({ id: BOOK_ID, name: 'Rayuela' }),
    ]);
    renderWithProviders(<GroupItems groupId={WORKSHOP.id} />);

    const drill = await screen.findByRole('link', { name: /Taladro/ });
    expect(within(drill).getByText('Reclamado')).toBeInTheDocument();
    expect(within(drill).getByText('Lo tiene mati')).toBeInTheDocument();
    const book = screen.getByRole('link', { name: /Rayuela/ });
    expect(within(book).queryByText('Reclamado')).not.toBeInTheDocument();
  });

  it('si la imagen no carga, muestra la inicial del objeto', async () => {
    respondWith([anItem({ image_url: 'https://example.com/rota.jpg' })]);
    renderWithProviders(<GroupItems groupId={WORKSHOP.id} />);

    fireEvent.error(await screen.findByRole('img', { name: 'Taladro' }));

    expect(screen.queryByRole('img', { name: 'Taladro' })).not.toBeInTheDocument();
    expect(screen.getByText('T')).toBeInTheDocument();
  });

  it('sin objetos lo dice', async () => {
    respondWith([]);
    renderWithProviders(<GroupItems groupId={WORKSHOP.id} />);

    expect(await screen.findByText(/todavía nadie cargó objetos/i)).toBeInTheDocument();
  });
});
