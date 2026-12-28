import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { GROUP_ID, groupDetail, LUCIA, MATI } from './group-fixtures';
import { GroupPage } from './group-page';

const navigation = vi.hoisted(() => ({ router: { push: vi.fn() } }));
vi.mock('next/navigation', () => ({ useRouter: () => navigation.router }));

const LUCAS = { id: '0193f0c6-7b3a-7000-8000-000000000003', username: 'lucas' };
const ANA_INVITATION = {
  id: '0193f0c6-7b3a-7000-8000-0000000000c1',
  group_id: GROUP_ID,
  group_name: 'Taller',
  invitee_id: '0193f0c6-7b3a-7000-8000-000000000004',
  invitee_username: 'ana',
  invited_by_username: 'mati',
  created_at: '2026-12-26T12:00:00Z',
};

/** Un backend mínimo en memoria: lo que cambian los pedidos se ve en las lecturas siguientes. */
function asMati() {
  const state = {
    group: structuredClone(groupDetail),
    pending: [ANA_INVITATION],
    candidateSearches: [] as string[],
    patches: [] as unknown[],
  };
  const base = `/api/groups/${GROUP_ID}`;
  server.use(
    http.get('/api/auth/me', () => HttpResponse.json(MATI)),
    http.get(base, () => HttpResponse.json(state.group)),
    // La sección de objetos tiene sus propios tests (`items/group-items.test.tsx`).
    http.get(`${base}/items`, () => HttpResponse.json([])),
    http.patch(base, async ({ request }) => {
      const body = (await request.json()) as { name?: string; description?: string };
      state.patches.push(body);
      state.group = { ...state.group, ...body, description: body.description || null };
      return HttpResponse.json(state.group);
    }),
    http.get(`${base}/candidates`, ({ request }) => {
      const q = new URL(request.url).searchParams.get('q') ?? '';
      state.candidateSearches.push(q);
      const invited = new Set(state.pending.map((p) => p.invitee_username));
      return HttpResponse.json(
        [LUCAS].filter((u) => u.username.includes(q) && !invited.has(u.username)),
      );
    }),
    http.get(`${base}/invitations`, () => HttpResponse.json(state.pending)),
    http.post(`${base}/invitations`, async ({ request }) => {
      const { username } = (await request.json()) as { username: string };
      state.pending = [
        ...state.pending,
        { ...ANA_INVITATION, id: crypto.randomUUID(), invitee_username: username },
      ];
      return HttpResponse.json({ id: crypto.randomUUID(), status: 'pending' }, { status: 201 });
    }),
    http.delete(`${base}/invitations/:invitationId`, ({ params }) => {
      state.pending = state.pending.filter((p) => p.id !== params.invitationId);
      return new HttpResponse(null, { status: 204 });
    }),
    http.delete(`${base}/members/:userId`, ({ params }) => {
      state.group = {
        ...state.group,
        members: state.group.members.filter((m) => m.id !== params.userId),
      };
      return new HttpResponse(null, { status: 204 });
    }),
  );
  return state;
}

describe('GroupPage como administrador', () => {
  it('no ofrece salir del grupo', async () => {
    asMati();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);

    await screen.findByRole('heading', { level: 1, name: 'Taller' });
    expect(screen.queryByRole('button', { name: 'Salir del grupo' })).not.toBeInTheDocument();
  });

  it('edita el nombre y la descripción', async () => {
    const state = asMati();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);
    const user = userEvent.setup();

    await user.click(await screen.findByRole('button', { name: 'Editar' }));
    const name = screen.getByLabelText('Nombre');
    await user.clear(name);
    await user.type(name, 'Taller del barrio');
    await user.clear(screen.getByLabelText('Descripción (opcional)'));
    await user.click(screen.getByRole('button', { name: 'Guardar' }));

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Taller del barrio' }),
    ).toBeInTheDocument();
    expect(state.patches).toEqual([{ name: 'Taller del barrio', description: '' }]);
    expect(screen.queryByText('Herramientas del barrio')).not.toBeInTheDocument();
  });

  it('busca desde 2 letras e invita', async () => {
    const state = asMati();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);
    const user = userEvent.setup();
    const search = await screen.findByLabelText('Buscar a quién invitar');

    await user.type(search, 'l');
    expect(state.candidateSearches).toEqual([]);
    await user.type(search, 'u');

    const results = await screen.findByRole('list', { name: 'Resultados de la búsqueda' });
    await user.click(within(results).getByRole('button', { name: 'Invitar a lucas' }));

    const pending = await screen.findByRole('list', { name: 'Invitaciones pendientes' });
    expect(await within(pending).findByText('lucas')).toBeInTheDocument();
    await vi.waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Invitar a lucas' })).not.toBeInTheDocument(),
    );
  });

  it('cancela una invitación pendiente', async () => {
    asMati();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);
    const user = userEvent.setup();

    const pending = await screen.findByRole('list', { name: 'Invitaciones pendientes' });
    await user.click(
      within(pending).getByRole('button', { name: 'Cancelar la invitación de ana' }),
    );

    expect(await screen.findByText('No hay invitaciones pendientes.')).toBeInTheDocument();
  });

  it('quita a un miembro después de confirmar', async () => {
    asMati();
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);
    const user = userEvent.setup();

    expect(screen.queryByRole('button', { name: 'Quitar a mati' })).not.toBeInTheDocument();
    await user.click(await screen.findByRole('button', { name: 'Quitar a lucia' }));
    await user.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Sí, quitar' }),
    );

    await vi.waitFor(() => expect(screen.queryByText(LUCIA.username)).not.toBeInTheDocument());
  });

  it('si no se puede quitar muestra el mensaje del backend', async () => {
    asMati();
    const message = 'Primero hay que devolver todo.';
    server.use(
      http.delete(`/api/groups/${GROUP_ID}/members/:userId`, () =>
        HttpResponse.json({ detail: message }, { status: 409 }),
      ),
    );
    renderWithProviders(<GroupPage groupId={GROUP_ID} />);
    const user = userEvent.setup();

    await user.click(await screen.findByRole('button', { name: 'Quitar a lucia' }));
    await user.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Sí, quitar' }),
    );

    expect(await screen.findByRole('alert')).toHaveTextContent(message);
  });
});
