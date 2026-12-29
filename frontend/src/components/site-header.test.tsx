import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { SiteHeader } from './site-header';
import { aReturn, aTransfer } from './transfers/transfer-fixtures';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const router = vi.hoisted(() => ({ push: vi.fn(), refresh: vi.fn() }));
vi.mock('next/navigation', () => ({ useRouter: () => router }));

const ME_URL = '/api/auth/me';

const signedIn = (pendingInvitations: object[] = [], transfers: object[] = []) =>
  server.use(
    http.get(ME_URL, () =>
      HttpResponse.json({ id: '0193f0c6-7b3a-7000-8000-000000000001', username: 'juan_99' }),
    ),
    http.get('/api/invitations', () => HttpResponse.json(pendingInvitations)),
    http.get('/api/transfers', () => HttpResponse.json(transfers)),
  );

const signedOut = () =>
  server.use(
    http.get(ME_URL, () =>
      HttpResponse.json({ detail: 'Iniciá sesión para seguir.' }, { status: 401 }),
    ),
  );

describe('SiteHeader', () => {
  beforeEach(() => {
    router.push.mockReset();
    router.refresh.mockReset();
  });

  it('muestra el nombre de la app con un link a la página inicial', async () => {
    signedOut();
    renderWithProviders(<SiteHeader />);

    expect(await screen.findByRole('link', { name: 'Préstamos en cadena' })).toHaveAttribute(
      'href',
      '/',
    );
  });

  it('sin sesión no muestra el botón para salir', async () => {
    signedOut();
    renderWithProviders(<SiteHeader />);

    await screen.findByRole('link', { name: 'Préstamos en cadena' });
    expect(screen.queryByRole('button', { name: 'Salir' })).not.toBeInTheDocument();
  });

  it('con sesión muestra el usuario y el botón para salir', async () => {
    signedIn();
    renderWithProviders(<SiteHeader />);

    expect(await screen.findByText('juan_99')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Salir' })).toBeInTheDocument();
  });

  it('con sesión muestra el enlace a las invitaciones, sin cantidad si no hay', async () => {
    signedIn();
    renderWithProviders(<SiteHeader />);

    const link = await screen.findByRole('link', { name: 'Invitaciones' });
    expect(link).toHaveAttribute('href', '/invitaciones');
  });

  it('con sesión muestra el enlace a mis objetos', async () => {
    signedIn();
    renderWithProviders(<SiteHeader />);

    expect(await screen.findByRole('link', { name: 'Mis objetos' })).toHaveAttribute(
      'href',
      '/objetos',
    );
  });

  it('con invitaciones pendientes muestra cuántas son', async () => {
    signedIn([{ id: 'a' }, { id: 'b' }]);
    renderWithProviders(<SiteHeader />);

    expect(
      await screen.findByRole('link', { name: 'Invitaciones (2 pendientes)' }),
    ).toHaveAttribute('href', '/invitaciones');
  });

  it('sin sesión no muestra el enlace a las invitaciones', async () => {
    signedOut();
    renderWithProviders(<SiteHeader />);

    await screen.findByRole('link', { name: 'Préstamos en cadena' });
    expect(screen.queryByRole('link', { name: /Invitaciones/ })).not.toBeInTheDocument();
  });

  it('"Salir" cierra la sesión y lleva a la pantalla de ingreso', async () => {
    const logout = vi.fn(() => new HttpResponse(null, { status: 204 }));
    signedIn();
    server.use(http.post('/api/auth/logout', logout));
    renderWithProviders(<SiteHeader />);

    await userEvent.click(await screen.findByRole('button', { name: 'Salir' }));

    await vi.waitFor(() => expect(router.push).toHaveBeenCalledWith('/ingresar'));
    expect(logout).toHaveBeenCalledOnce();
    expect(screen.queryByText('juan_99')).not.toBeInTheDocument();
  });

  it('el enlace a pedidos cuenta los que esperan una respuesta mía', async () => {
    signedIn(
      [],
      [
        aTransfer({ actions: ['approve', 'reject', 'cancel'] }),
        aTransfer({ id: 'b', status: 'approved', actions: ['confirm', 'cancel'] }),
        aTransfer({ id: 'c', actions: ['cancel'] }),
      ],
    );
    renderWithProviders(<SiteHeader />);

    const link = await screen.findByRole('link', { name: 'Pedidos (2 esperan tu respuesta)' });
    expect(link).toHaveAttribute('href', '/pedidos');
    expect(link).toHaveTextContent('2');
  });

  it('una devolución por confirmar también cuenta', async () => {
    signedIn([], [aReturn()]);
    renderWithProviders(<SiteHeader />);

    expect(
      await screen.findByRole('link', { name: 'Pedidos (1 espera tu respuesta)' }),
    ).toBeInTheDocument();
  });

  it('sin pedidos para responder, el enlace no lleva número', async () => {
    signedIn([], [aTransfer({ actions: ['cancel'] })]);
    renderWithProviders(<SiteHeader />);

    const link = await screen.findByRole('link', { name: 'Pedidos' });
    expect(link).toHaveTextContent(/^Pedidos$/);
  });
});
