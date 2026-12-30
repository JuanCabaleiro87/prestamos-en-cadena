import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import {
  anItem,
  CATEGORIES,
  ITEM_ID,
  type ItemResponse,
  LUCIA,
  MATI,
  WORKSHOP,
} from './item-fixtures';
import { ItemPage } from './item-page';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const navigation = vi.hoisted(() => ({ router: { push: vi.fn() } }));
vi.mock('next/navigation', () => ({ useRouter: () => navigation.router }));

const LIBRARY = { id: '0193f0c6-7b3a-7000-8000-0000000000a2', name: 'Biblioteca' };
const ITEM_URL = `/api/items/${ITEM_ID}`;

function scenario(me: { id: string; username: string }, item: ItemResponse = anItem()) {
  server.use(
    http.get('/api/auth/me', () => HttpResponse.json(me)),
    http.get(ITEM_URL, () => HttpResponse.json(item)),
    http.get('/api/categories', () => HttpResponse.json(CATEGORIES)),
    http.get(`${ITEM_URL}/custody`, () =>
      HttpResponse.json([{ holder: LUCIA, since: '2026-12-28T10:00:00Z', until: null, days: 1 }]),
    ),
    http.get('/api/groups', () =>
      HttpResponse.json(
        [WORKSHOP, LIBRARY].map((group) => ({
          ...group,
          description: null,
          is_admin: false,
          member_count: 2,
        })),
      ),
    ),
  );
}

describe('ItemPage', () => {
  beforeEach(() => navigation.router.push.mockReset());

  it('al dueño le muestra el detalle y sus acciones', async () => {
    scenario(LUCIA);
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(await screen.findByRole('heading', { name: 'Taladro' })).toBeInTheDocument();
    expect(screen.getByText('Con mecha de 8 mm')).toBeInTheDocument();
    expect(screen.getByText('Herramientas')).toBeInTheDocument();
    expect(screen.getByText('Disponible')).toBeInTheDocument();
    expect(screen.getByText(/Pide tu aprobación antes de prestarse/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Editar' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Eliminar' })).toBeInTheDocument();
    const select = await screen.findByLabelText('Grupo');
    await vi.waitFor(() => expect(select).toHaveValue(WORKSHOP.id));
  });

  it('dice quién tiene el objeto si no lo tiene el dueño', async () => {
    scenario(LUCIA, anItem({ state: 'lent', holder: MATI }));
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(await screen.findByText('Lo tiene mati')).toBeInTheDocument();
    expect(screen.getByText('Prestado')).toBeInTheDocument();
  });

  it('al dueño le cuenta los días con quien lo tiene', async () => {
    scenario(LUCIA, anItem({ state: 'lent', holder: MATI, held_days: 75 }));
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(
      await screen.findByText(
        'mati lleva 75 días con tu Taladro. ¿Lo estará cuidando o ya lo adoptó?',
      ),
    ).toBeInTheDocument();
  });

  it('marca el objeto reclamado', async () => {
    scenario(MATI, anItem({ state: 'lent', holder: MATI, reclaimed: true }));
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(await screen.findByText('Reclamado')).toBeInTheDocument();
  });

  it('un miembro pide prestado un objeto disponible', async () => {
    let current = anItem({ actions: ['request'] });
    server.use(
      http.get('/api/auth/me', () => HttpResponse.json(MATI)),
      http.get(ITEM_URL, () => HttpResponse.json(current)),
      http.post(`${ITEM_URL}/transfers`, () => {
        current = anItem({ state: 'in_transfer' });
        return HttpResponse.json({}, { status: 201 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Pedir prestado' }));

    expect(await screen.findByText('En traspaso')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Pedir prestado' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Ver mis pedidos' })).toHaveAttribute(
      'href',
      '/pedidos',
    );
  });

  it('si otro lo pidió antes, muestra el aviso', async () => {
    scenario(MATI, anItem({ actions: ['request'] }));
    server.use(
      http.post(`${ITEM_URL}/transfers`, () =>
        HttpResponse.json(
          { detail: 'Llegaste tarde: alguien ya pidió ese objeto.' },
          { status: 409 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Pedir prestado' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Llegaste tarde/);
  });

  it('sin acciones, no ofrece pedirlo, devolverlo ni reclamarlo', async () => {
    scenario(MATI, anItem({ state: 'in_transfer' }));
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await screen.findByRole('heading', { name: 'Taladro' });
    for (const name of ['Pedir prestado', 'Devolver', 'Reclamar']) {
      expect(screen.queryByRole('button', { name })).not.toBeInTheDocument();
    }
  });

  it('quien lo tiene lo devuelve después de confirmar', async () => {
    let current = anItem({ state: 'lent', holder: MATI, actions: ['return'] });
    const returned = vi.fn();
    server.use(
      http.get('/api/auth/me', () => HttpResponse.json(MATI)),
      http.get(ITEM_URL, () => HttpResponse.json(current)),
      http.post(`${ITEM_URL}/return`, () => {
        returned();
        current = anItem({ state: 'in_transfer', holder: MATI });
        return HttpResponse.json({}, { status: 201 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Devolver' }));
    const dialog = await screen.findByRole('alertdialog');
    expect(dialog).toHaveTextContent(/se lo devolvés a lucia/i);
    await user.click(within(dialog).getByRole('button', { name: 'Sí, devolver' }));

    expect(await screen.findByText('En traspaso')).toBeInTheDocument();
    expect(returned).toHaveBeenCalledOnce();
    expect(screen.getByText(/Falta que lucia confirme/)).toBeInTheDocument();
  });

  it('el dueño reclama después del aviso', async () => {
    let current = anItem({ state: 'lent', holder: MATI, actions: ['reclaim'] });
    server.use(
      http.get('/api/auth/me', () => HttpResponse.json(LUCIA)),
      http.get(ITEM_URL, () => HttpResponse.json(current)),
      http.get('/api/categories', () => HttpResponse.json(CATEGORIES)),
      http.get('/api/groups', () => HttpResponse.json([])),
      http.post(`${ITEM_URL}/reclaim`, () => {
        current = anItem({ state: 'lent', holder: MATI, reclaimed: true });
        return HttpResponse.json(current);
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Reclamar' }));
    const dialog = await screen.findByRole('alertdialog');
    expect(dialog).toHaveTextContent(/se cancela cualquier traspaso en curso/);
    expect(dialog).toHaveTextContent(/hasta que confirmes que lo recibiste/);
    await user.click(within(dialog).getByRole('button', { name: 'Sí, reclamar' }));

    expect(await screen.findByText('Reclamado')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Reclamar' })).not.toBeInTheDocument();
  });

  it('si el dueño cancela el aviso, no reclama', async () => {
    const reclaimed = vi.fn();
    scenario(LUCIA, anItem({ state: 'lent', holder: MATI, actions: ['reclaim'] }));
    server.use(
      http.post(`${ITEM_URL}/reclaim`, () => {
        reclaimed();
        return HttpResponse.json({});
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Reclamar' }));
    await user.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Cancelar' }),
    );

    expect(reclaimed).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Reclamar' })).toBeInTheDocument();
  });

  it('si no se puede reclamar, muestra el motivo', async () => {
    scenario(LUCIA, anItem({ state: 'in_transfer', holder: MATI, actions: ['reclaim'] }));
    server.use(
      http.post(`${ITEM_URL}/reclaim`, () =>
        HttpResponse.json({ detail: 'Ese objeto ya está volviendo a su dueño.' }, { status: 409 }),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Reclamar' }));
    await user.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Sí, reclamar' }),
    );

    expect(await screen.findByRole('alert')).toHaveTextContent(/ya está volviendo/);
  });

  it('el dueño cambia el objeto de grupo', async () => {
    scenario(LUCIA);
    let body: unknown;
    server.use(
      http.put(`${ITEM_URL}/group`, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(anItem({ group: LIBRARY }));
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.selectOptions(
      await screen.findByLabelText('Grupo'),
      await screen.findByRole('option', { name: 'Biblioteca' }),
    );

    await vi.waitFor(() => expect(body).toEqual({ group_id: LIBRARY.id }));
    await vi.waitFor(() => expect(screen.getByLabelText('Grupo')).toHaveValue(LIBRARY.id));
  });

  it('el dueño quita el objeto del grupo', async () => {
    scenario(LUCIA);
    let body: unknown;
    server.use(
      http.put(`${ITEM_URL}/group`, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(anItem({ group: null }));
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.selectOptions(
      await screen.findByLabelText('Grupo'),
      screen.getByRole('option', { name: 'Sin grupo (solo lo ves vos)' }),
    );

    await vi.waitFor(() => expect(body).toEqual({ group_id: null }));
  });

  it('si el objeto no lo tiene el dueño, no deja cambiarlo de grupo ni eliminarlo', async () => {
    scenario(LUCIA, anItem({ state: 'lent' }));
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(await screen.findByLabelText('Grupo')).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Eliminar' })).toBeDisabled();
    expect(screen.getByText(/cuando vuelva a tus manos/)).toBeInTheDocument();
  });

  it('el dueño edita los datos', async () => {
    scenario(LUCIA);
    let body: unknown;
    server.use(
      http.patch(ITEM_URL, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(anItem({ name: 'Taladro inalámbrico' }));
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Editar' }));
    const name = await screen.findByLabelText('Nombre');
    await user.clear(name);
    await user.type(name, 'Taladro inalámbrico');
    await user.click(screen.getByRole('button', { name: 'Guardar' }));

    expect(await screen.findByRole('heading', { name: 'Taladro inalámbrico' })).toBeInTheDocument();
    expect(body).toEqual({
      name: 'Taladro inalámbrico',
      description: 'Con mecha de 8 mm',
      category: 'herramientas',
      image_url: '',
      requires_approval: true,
    });
  });

  it('el dueño elimina el objeto después de confirmar y vuelve a sus objetos', async () => {
    scenario(LUCIA);
    const deleted = vi.fn();
    server.use(
      http.delete(ITEM_URL, () => {
        deleted();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await user.click(await screen.findByRole('button', { name: 'Eliminar' }));
    const dialog = await screen.findByRole('alertdialog');
    expect(within(dialog).getByText(/desaparece de la app, no de tu casa/)).toBeInTheDocument();
    await user.click(within(dialog).getByRole('button', { name: 'Sí, eliminar' }));

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/objetos'));
    expect(deleted).toHaveBeenCalledOnce();
  });

  it('al dueño le muestra el historial', async () => {
    scenario(LUCIA);
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(await screen.findByRole('heading', { name: 'Historial' })).toBeInTheDocument();
  });

  it('a un miembro no le muestra el historial', async () => {
    scenario(MATI, anItem({ state: 'lent', holder: MATI }));
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    await screen.findByRole('heading', { name: 'Taladro' });
    expect(screen.queryByRole('heading', { name: 'Historial' })).not.toBeInTheDocument();
  });

  it('a un miembro del grupo le muestra el detalle y el dueño, sin acciones', async () => {
    scenario(MATI);
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(await screen.findByRole('heading', { name: 'Taladro' })).toBeInTheDocument();
    expect(screen.getByText(/De lucia/)).toBeInTheDocument();
    expect(screen.getByText(/En Taller/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Editar' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Eliminar' })).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Grupo')).not.toBeInTheDocument();
  });

  it('si el objeto no existe o no lo puede ver, lo dice y lleva a sus objetos', async () => {
    server.use(
      http.get('/api/auth/me', () => HttpResponse.json(MATI)),
      http.get(ITEM_URL, () =>
        HttpResponse.json({ detail: 'Ese objeto no existe (o no lo podés ver).' }, { status: 404 }),
      ),
    );
    renderWithProviders(<ItemPage itemId={ITEM_ID} />);

    expect(
      await screen.findByText('Ese objeto no existe (o no lo podés ver).'),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Volver a tus objetos' })).toHaveAttribute(
      'href',
      '/objetos',
    );
  });
});
