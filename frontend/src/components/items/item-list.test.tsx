import { screen, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { anItem, MATI } from './item-fixtures';
import { ItemList } from './item-list';

const BOOK_ID = '0193f0c6-7b3a-7000-8000-0000000000b2';

const respondWith = (body: object) =>
  server.use(http.get('/api/items', () => HttpResponse.json(body)));

describe('ItemList', () => {
  it('lista mis objetos con su categoría, su estado y su grupo', async () => {
    respondWith([
      anItem({
        id: BOOK_ID,
        name: 'Rayuela',
        category: { slug: 'libros', name: 'Libros' },
        group: null,
      }),
      anItem(),
    ]);
    renderWithProviders(<ItemList />);

    const book = await screen.findByRole('link', { name: /Rayuela/ });
    expect(book).toHaveAttribute('href', `/objetos/${BOOK_ID}`);
    expect(within(book).getByText('Libros')).toBeInTheDocument();
    expect(within(book).getByText('Sin grupo')).toBeInTheDocument();

    const drill = screen.getByRole('link', { name: /Taladro/ });
    expect(within(drill).getByText('En Taller')).toBeInTheDocument();
    expect(within(drill).getByText('Disponible')).toBeInTheDocument();
  });

  it('dice quién tiene los objetos prestados', async () => {
    respondWith([anItem({ state: 'lent', holder: MATI })]);
    renderWithProviders(<ItemList />);

    const drill = await screen.findByRole('link', { name: /Taladro/ });
    expect(within(drill).getByText('Prestado')).toBeInTheDocument();
    expect(within(drill).getByText('Lo tiene mati')).toBeInTheDocument();
  });

  it('cuenta los días con quien lo tiene', async () => {
    respondWith([anItem({ state: 'lent', holder: MATI, held_days: 47 })]);
    renderWithProviders(<ItemList />);

    const drill = await screen.findByRole('link', { name: /Taladro/ });
    expect(within(drill).getByText('mati lleva 47 días con tu Taladro')).toBeInTheDocument();
    expect(within(drill).queryByText('Lo tiene mati')).not.toBeInTheDocument();
  });

  it('marca los objetos reclamados', async () => {
    respondWith([anItem({ state: 'lent', holder: MATI, reclaimed: true })]);
    renderWithProviders(<ItemList />);

    const drill = await screen.findByRole('link', { name: /Taladro/ });
    expect(within(drill).getByText('Reclamado')).toBeInTheDocument();
  });

  it('no dice quién lo tiene si está con su dueño', async () => {
    respondWith([anItem()]);
    renderWithProviders(<ItemList />);

    await screen.findByRole('link', { name: /Taladro/ });
    expect(screen.queryByText(/Lo tiene/)).not.toBeInTheDocument();
  });

  it('sin objetos invita a cargar el primero', async () => {
    respondWith([]);
    renderWithProviders(<ItemList />);

    expect(await screen.findByText(/todavía no cargaste objetos/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Cargar un objeto' })).toHaveAttribute(
      'href',
      '/objetos/nuevo',
    );
  });
});
