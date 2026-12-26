import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { MY_GROUPS_QUERY_KEY } from '@/lib/groups/group';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { InvitationList } from './invitation-list';

const INVITATION = {
  id: '0193f0c6-7b3a-7000-8000-0000000000c1',
  group_id: '0193f0c6-7b3a-7000-8000-0000000000a1',
  group_name: 'Taller',
  invitee_id: '0193f0c6-7b3a-7000-8000-000000000002',
  invitee_username: 'lucia',
  invited_by_username: 'mati',
  created_at: '2026-12-26T12:00:00Z',
};

/** Un backend mínimo: responder una invitación la saca de la lista. */
function withInvitations(answer: 'accept' | 'reject', status = 200, detail?: string) {
  const state = { pending: [INVITATION], answered: [] as string[] };
  server.use(
    http.get('/api/invitations', () => HttpResponse.json(state.pending)),
    http.post(`/api/invitations/:id/${answer}`, ({ params }) => {
      if (detail) return HttpResponse.json({ detail }, { status });
      state.answered.push(String(params.id));
      state.pending = [];
      return answer === 'accept'
        ? HttpResponse.json({ id: INVITATION.group_id, name: 'Taller' })
        : new HttpResponse(null, { status: 204 });
    }),
  );
  return state;
}

describe('InvitationList', () => {
  it('muestra quién me invitó y a qué grupo', async () => {
    withInvitations('accept');
    renderWithProviders(<InvitationList />);

    const item = await screen.findByRole('listitem');
    expect(item).toHaveTextContent('mati te invitó a Taller');
  });

  it('al aceptar la invitación desaparece y mis grupos se actualizan', async () => {
    const state = withInvitations('accept');
    const { queryClient } = renderWithProviders(<InvitationList />);
    queryClient.setQueryData(MY_GROUPS_QUERY_KEY, []);

    await userEvent.click(
      await screen.findByRole('button', { name: 'Aceptar la invitación a Taller' }),
    );

    expect(await screen.findByText(/no tenés invitaciones pendientes/i)).toBeInTheDocument();
    expect(state.answered).toEqual([INVITATION.id]);
    expect(queryClient.getQueryState(MY_GROUPS_QUERY_KEY)?.isInvalidated).toBe(true);
  });

  it('al rechazar la invitación desaparece', async () => {
    const state = withInvitations('reject');
    renderWithProviders(<InvitationList />);

    await userEvent.click(
      await screen.findByRole('button', { name: 'Rechazar la invitación a Taller' }),
    );

    expect(await screen.findByText(/no tenés invitaciones pendientes/i)).toBeInTheDocument();
    expect(state.answered).toEqual([INVITATION.id]);
  });

  it('si la invitación ya no está pendiente muestra el mensaje del backend', async () => {
    const message = 'Esa invitación ya fue respondida o cancelada.';
    withInvitations('accept', 409, message);
    renderWithProviders(<InvitationList />);

    const item = await screen.findByRole('listitem');
    await userEvent.click(within(item).getByRole('button', { name: /Aceptar/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent(message);
  });

  it('sin invitaciones lo dice', async () => {
    server.use(http.get('/api/invitations', () => HttpResponse.json([])));
    renderWithProviders(<InvitationList />);

    expect(await screen.findByText(/no tenés invitaciones pendientes/i)).toBeInTheDocument();
  });
});
