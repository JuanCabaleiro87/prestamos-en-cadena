import { screen, within } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { GroupList } from './group-list';

const groups = [
  {
    id: '0193f0c6-7b3a-7000-8000-0000000000a1',
    name: 'Biblioteca',
    description: 'Libros que vuelven (a veces)',
    is_admin: false,
    member_count: 4,
  },
  {
    id: '0193f0c6-7b3a-7000-8000-0000000000a2',
    name: 'Taller',
    description: null,
    is_admin: true,
    member_count: 1,
  },
];

const respondWith = (body: object, status = 200) =>
  server.use(http.get('/api/groups', () => HttpResponse.json(body, { status })));

describe('GroupList', () => {
  it('lista mis grupos con su cantidad de miembros y una marca en los que administro', async () => {
    respondWith(groups);
    renderWithProviders(<GroupList />);

    const library = await screen.findByRole('link', { name: /Biblioteca/ });
    expect(library).toHaveAttribute('href', `/grupos/${groups[0]!.id}`);
    expect(within(library).getByText('4 miembros')).toBeInTheDocument();
    expect(within(library).queryByText('Administrás')).not.toBeInTheDocument();

    const workshop = screen.getByRole('link', { name: /Taller/ });
    expect(within(workshop).getByText('1 miembro')).toBeInTheDocument();
    expect(within(workshop).getByText('Administrás')).toBeInTheDocument();
  });

  it('sin grupos invita a crear el primero', async () => {
    respondWith([]);
    renderWithProviders(<GroupList />);

    expect(await screen.findByText(/todavía no tenés grupos/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Crear grupo' })).toHaveAttribute(
      'href',
      '/grupos/nuevo',
    );
  });

  it('con grupos también se puede crear otro', async () => {
    respondWith(groups);
    renderWithProviders(<GroupList />);

    expect(await screen.findByRole('link', { name: 'Crear grupo' })).toHaveAttribute(
      'href',
      '/grupos/nuevo',
    );
  });

  it('si la API falla lo avisa', async () => {
    respondWith({ detail: 'Error' }, 500);
    renderWithProviders(<GroupList />);

    expect(await screen.findByRole('alert')).toHaveTextContent(/algo salió mal/i);
  });
});
