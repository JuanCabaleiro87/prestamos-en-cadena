import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { LUCIA, MATI } from '@/components/items/item-fixtures';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { ANA, aReturn, aTransfer, CATAN, TRANSFER_ID } from './transfer-fixtures';
import { TransferList } from './transfer-list';
import type { Transfer } from '@/lib/transfers/transfer';

const TRANSFER_URL = `/api/transfers/${TRANSFER_ID}`;

function scenario(me: { id: string; username: string }, transfers: Transfer[]) {
  server.use(
    http.get('/api/auth/me', () => HttpResponse.json(me)),
    http.get('/api/transfers', () => HttpResponse.json(transfers)),
  );
}

/** Registra la acción pedida y responde con el pedido que devuelve `next`. */
function onAction(action: string, next: Transfer) {
  const calls: string[] = [];
  server.use(
    http.post(`${TRANSFER_URL}/${action}`, () => {
      calls.push(action);
      return HttpResponse.json(next);
    }),
  );
  return calls;
}

describe('TransferList', () => {
  it('sin pedidos lo dice', async () => {
    scenario(LUCIA, []);
    renderWithProviders(<TransferList />);

    expect(await screen.findByText(/No tenés pedidos en curso/)).toBeInTheDocument();
  });

  it('a quien tiene el objeto le muestra el pedido y sus acciones', async () => {
    scenario(LUCIA, [aTransfer()]);
    renderWithProviders(<TransferList />);

    const card = await screen.findByRole('listitem');
    expect(card).toHaveTextContent('mati te pidió Catán');
    expect(within(card).getByRole('link', { name: 'Catán' })).toHaveAttribute(
      'href',
      `/objetos/${CATAN.id}`,
    );
    expect(card).toHaveTextContent('Falta tu respuesta');
    for (const name of ['Aprobar', 'Rechazar', 'Cancelar el traspaso']) {
      expect(within(card).getByRole('button', { name })).toBeInTheDocument();
    }
  });

  it('aprobar manda la acción y vuelve a pedir el listado', async () => {
    const approved = aTransfer({ status: 'approved', holder_approved: true, actions: ['cancel'] });
    let current = [aTransfer()];
    server.use(
      http.get('/api/auth/me', () => HttpResponse.json(LUCIA)),
      http.get('/api/transfers', () => HttpResponse.json(current)),
      http.post(`${TRANSFER_URL}/approve`, () => {
        current = [approved];
        return HttpResponse.json(approved);
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    await user.click(await screen.findByRole('button', { name: 'Aprobar' }));

    expect(await screen.findByText(/falta que mati confirme que lo recibió/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Aprobar' })).not.toBeInTheDocument();
  });

  it('a quien lo pidió solo le deja cancelar mientras espera', async () => {
    scenario(MATI, [aTransfer({ actions: ['cancel'] })]);
    renderWithProviders(<TransferList />);

    const card = await screen.findByRole('listitem');
    expect(card).toHaveTextContent('Pediste Catán a lucia');
    expect(card).toHaveTextContent('Falta la respuesta de lucia');
    expect(
      within(card)
        .getAllByRole('button')
        .map((b) => b.textContent),
    ).toEqual(['Cancelar el traspaso']);
  });

  it('con el pedido aprobado, quien lo pidió confirma que lo recibió', async () => {
    scenario(MATI, [
      aTransfer({ status: 'approved', holder_approved: true, actions: ['confirm', 'cancel'] }),
    ]);
    const calls = onAction('confirm', aTransfer({ status: 'completed', actions: [] }));
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    await user.click(await screen.findByRole('button', { name: 'Ya lo recibí' }));

    await vi.waitFor(() => expect(calls).toEqual(['confirm']));
  });

  it('rechazar pide confirmación', async () => {
    scenario(LUCIA, [aTransfer()]);
    const calls = onAction('reject', aTransfer({ status: 'rejected', actions: [] }));
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    await user.click(await screen.findByRole('button', { name: 'Rechazar' }));
    expect(calls).toEqual([]);
    const dialog = await screen.findByRole('alertdialog');
    await user.click(within(dialog).getByRole('button', { name: 'Sí, rechazar' }));

    await vi.waitFor(() => expect(calls).toEqual(['reject']));
  });

  it('cancelar pide confirmación', async () => {
    scenario(MATI, [aTransfer({ actions: ['cancel'] })]);
    const calls = onAction('cancel', aTransfer({ status: 'cancelled', actions: [] }));
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    await user.click(await screen.findByRole('button', { name: 'Cancelar el traspaso' }));
    const dialog = await screen.findByRole('alertdialog');
    await user.click(within(dialog).getByRole('button', { name: 'Sí, cancelar' }));

    await vi.waitFor(() => expect(calls).toEqual(['cancel']));
  });

  it('al dueño de un traspaso en cadena le dice qué aprobaciones faltan', async () => {
    scenario(LUCIA, [
      aTransfer({
        requester: ANA,
        holder: MATI,
        needs_owner_approval: true,
        holder_approved: false,
        owner_approved: false,
      }),
    ]);
    renderWithProviders(<TransferList />);

    const card = await screen.findByRole('listitem');
    expect(card).toHaveTextContent('ana le pidió tu Catán a mati');
    expect(card).toHaveTextContent('Falta la respuesta de mati y la tuya');
  });

  it('al dueño le muestra la devolución para confirmarla', async () => {
    scenario(LUCIA, [aReturn()]);
    const calls = onAction('confirm', aReturn({ status: 'completed', actions: [] }));
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    const card = await screen.findByRole('listitem');
    expect(card).toHaveTextContent('mati te está devolviendo Catán');
    expect(card).toHaveTextContent('Cuando lo tengas en tus manos, confirmá que lo recibiste.');
    expect(
      within(card).getByRole('button', { name: 'Cancelar la devolución' }),
    ).toBeInTheDocument();
    server.use(http.get('/api/transfers', () => HttpResponse.json([])));
    await user.click(within(card).getByRole('button', { name: 'Ya lo recibí' }));

    expect(await screen.findByText(/No tenés pedidos en curso/)).toBeInTheDocument();
    expect(calls).toEqual(['confirm']);
  });

  it('a quien devuelve le dice que falta la confirmación del dueño', async () => {
    scenario(MATI, [aReturn({ actions: ['cancel'] })]);
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    const card = await screen.findByRole('listitem');
    expect(card).toHaveTextContent('Le estás devolviendo Catán a lucia');
    expect(card).toHaveTextContent('Falta que lucia confirme que lo recibió.');
    expect(within(card).queryByRole('button', { name: 'Ya lo recibí' })).not.toBeInTheDocument();
    await user.click(within(card).getByRole('button', { name: 'Cancelar la devolución' }));
    expect(await screen.findByRole('alertdialog')).toHaveTextContent(/sigue con vos/);
  });

  it('si la acción falla, muestra el motivo', async () => {
    scenario(LUCIA, [aTransfer()]);
    server.use(
      http.post(`${TRANSFER_URL}/approve`, () =>
        HttpResponse.json(
          { detail: 'Ese pedido ya no está esperando respuestas.' },
          { status: 409 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<TransferList />);

    await user.click(await screen.findByRole('button', { name: 'Aprobar' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('ya no está esperando');
  });
});
