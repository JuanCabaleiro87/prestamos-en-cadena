import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { NewGroupForm } from './new-group-form';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const navigation = vi.hoisted(() => ({ router: { push: vi.fn() } }));
vi.mock('next/navigation', () => ({ useRouter: () => navigation.router }));

const GROUP_ID = '0193f0c6-7b3a-7000-8000-0000000000a1';

async function fillAndSubmit(name: string, description = '') {
  const user = userEvent.setup();
  if (name) await user.type(screen.getByLabelText('Nombre'), name);
  if (description) await user.type(screen.getByLabelText('Descripción (opcional)'), description);
  await user.click(screen.getByRole('button', { name: 'Crear grupo' }));
}

describe('NewGroupForm', () => {
  beforeEach(() => navigation.router.push.mockReset());

  it('valida el nombre y la descripción sin llamar a la API', async () => {
    const requests = vi.fn();
    server.use(http.post('/api/groups', requests));
    renderWithProviders(<NewGroupForm />);

    await fillAndSubmit('ab', 'a'.repeat(301));

    expect(
      await screen.findByText('El nombre del grupo tiene que tener entre 3 y 50 caracteres.'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('La descripción puede tener hasta 300 caracteres.'),
    ).toBeInTheDocument();
    expect(requests).not.toHaveBeenCalled();
  });

  it('crea el grupo y lleva a su página', async () => {
    let body: unknown;
    server.use(
      http.post('/api/groups', async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({ id: GROUP_ID, name: 'Taller' }, { status: 201 });
      }),
    );
    renderWithProviders(<NewGroupForm />);

    await fillAndSubmit('  Taller ', 'Herramientas del barrio');

    await vi.waitFor(() =>
      expect(navigation.router.push).toHaveBeenCalledWith(`/grupos/${GROUP_ID}`),
    );
    expect(body).toEqual({ name: 'Taller', description: 'Herramientas del barrio' });
  });

  it('sin descripción la manda vacía como null', async () => {
    let body: unknown;
    server.use(
      http.post('/api/groups', async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({ id: GROUP_ID }, { status: 201 });
      }),
    );
    renderWithProviders(<NewGroupForm />);

    await fillAndSubmit('Taller');

    await vi.waitFor(() => expect(body).toEqual({ name: 'Taller', description: null }));
  });

  it('muestra el error del backend', async () => {
    server.use(
      http.post('/api/groups', () =>
        HttpResponse.json(
          { detail: 'El nombre del grupo tiene que tener entre 3 y 50 caracteres.' },
          { status: 422 },
        ),
      ),
    );
    renderWithProviders(<NewGroupForm />);

    await fillAndSubmit('Taller');

    expect(await screen.findByRole('alert')).toHaveTextContent(/entre 3 y 50 caracteres/);
    expect(navigation.router.push).not.toHaveBeenCalled();
  });
});
