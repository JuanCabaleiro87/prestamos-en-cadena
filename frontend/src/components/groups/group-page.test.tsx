import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { GROUP_ID, groupDetail, LUCIA } from './group-fixtures';
import { GroupPage } from './group-page';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const navigation = vi.hoisted(() => ({ router: { push: vi.fn() } }));
vi.mock('next/navigation', () => ({ useRouter: () => navigation.router }));

const LEAVE_URL = `/api/groups/${GROUP_ID}/leave`;

function asLucia(detail: object = groupDetail, status = 200) {
  server.use(
    http.get('/api/auth/me', () => HttpResponse.json(LUCIA)),
    http.get(`/api/groups/${GROUP_ID}`, () => HttpResponse.json(detail, { status })),
    // La sección de objetos tiene sus propios tests (`items/group-items.test.tsx`).
    http.get(`/api/groups/${GROUP_ID}/items`, () => HttpResponse.json([])),
  );
}

async function leave() {
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Salir del grupo' }));
  const dialog = await screen.findByRole('alertdialog');
  await user.click(within(dialog).getByRole('button', { name: 'Sí, salir' }));
}

describe('GroupPage como miembro común', () => {
  beforeEach(() => navigation.router.push.mockReset());

  it('muestra el grupo y sus miembros, con el administrador marcado', async () => {
    asLucia();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);

    expect(await screen.findByRole('heading', { level: 1, name: 'Taller' })).toBeInTheDocument();
    expect(screen.getByText('Herramientas del barrio')).toBeInTheDocument();
    const members = screen.getAllByRole('listitem');
    expect(members.map((item) => item.textContent)).toEqual([
      expect.stringContaining('mati'),
      expect.stringContaining('lucia'),
    ]);
    expect(within(members[0]!).getByText('Administra')).toBeInTheDocument();
  });

  it('no muestra las acciones del administrador', async () => {
    asLucia();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);

    await screen.findByRole('heading', { level: 1, name: 'Taller' });
    expect(screen.queryByLabelText('Buscar a quién invitar')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /quitar/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Editar' })).not.toBeInTheDocument();
  });

  it('sale del grupo después de confirmar y vuelve al inicio', async () => {
    asLucia();
    const left = vi.fn(() => new HttpResponse(null, { status: 204 }));
    server.use(http.post(LEAVE_URL, left));
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);

    await leave();

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/'));
    expect(left).toHaveBeenCalledOnce();
  });

  it('si cancela la confirmación no sale', async () => {
    asLucia();
    const left = vi.fn(() => new HttpResponse(null, { status: 204 }));
    server.use(http.post(LEAVE_URL, left));
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);
    const user = userEvent.setup();

    await user.click(await screen.findByRole('button', { name: 'Salir del grupo' }));
    await user.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Cancelar' }),
    );

    expect(left).not.toHaveBeenCalled();
  });

  it('si no puede salir muestra el mensaje del backend', async () => {
    asLucia();
    const message = 'Primero hay que devolver todo.';
    server.use(http.post(LEAVE_URL, () => HttpResponse.json({ detail: message }, { status: 409 })));
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);

    await leave();

    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(navigation.router.push).not.toHaveBeenCalled();
  });

  it('si el grupo no existe o no soy parte lo dice', async () => {
    asLucia({ detail: 'Ese grupo no existe (o no sos parte).' }, 404);
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);

    expect(await screen.findByText('Ese grupo no existe (o no sos parte).')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Volver a tus grupos' })).toHaveAttribute('href', '/');
  });
});
