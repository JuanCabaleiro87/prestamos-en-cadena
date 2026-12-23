import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { SESSION_QUERY_KEY } from '@/lib/auth/use-session';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { RegisterForm } from './register-form';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const navigation = vi.hoisted(() => ({
  router: { push: vi.fn(), refresh: vi.fn() },
  searchParams: new URLSearchParams(),
}));
vi.mock('next/navigation', () => ({
  useRouter: () => navigation.router,
  useSearchParams: () => navigation.searchParams,
}));

const REGISTER_URL = '/api/auth/register';
// Al azar en cada corrida: no hay contraseñas fijas en el código.
const VALID_PASSWORD = crypto.randomUUID();
const CREATED_USER = { id: '0193f0c6-7b3a-7000-8000-000000000001', username: 'juan_99' };

async function fillAndSubmit(username: string, password: string) {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Usuario'), username);
  await user.type(screen.getByLabelText('Contraseña'), password);
  await user.click(screen.getByRole('button', { name: 'Crear cuenta' }));
}

function respondWith(status: number, body: object) {
  server.use(http.post(REGISTER_URL, () => HttpResponse.json(body, { status })));
}

describe('RegisterForm', () => {
  beforeEach(() => {
    navigation.router.push.mockReset();
    navigation.router.refresh.mockReset();
    navigation.searchParams = new URLSearchParams();
  });

  it('muestra los errores de validación sin enviar nada a la API', async () => {
    const requests = vi.fn();
    server.use(http.post(REGISTER_URL, requests));
    renderWithProviders(<RegisterForm />);

    await fillAndSubmit('ab', 'corta');

    expect(await screen.findByText(/entre 3 y 20 caracteres/)).toBeInTheDocument();
    expect(screen.getByText(/entre 8 y 128 caracteres/)).toBeInTheDocument();
    expect(requests).not.toHaveBeenCalled();
  });

  it('rechaza caracteres que no sean letras, números o guión bajo', async () => {
    renderWithProviders(<RegisterForm />);

    await fillAndSubmit('josé pérez', VALID_PASSWORD);

    expect(await screen.findByText(/letras sin acentos, números o guión bajo/)).toBeInTheDocument();
  });

  it('si el usuario ya existe, muestra el error en el campo usuario', async () => {
    respondWith(409, { detail: 'Ese usuario ya está tomado. Probá con otro.' });
    renderWithProviders(<RegisterForm />);

    await fillAndSubmit('juan_99', VALID_PASSWORD);

    expect(
      await screen.findByText('Ese usuario ya está tomado. Probá con otro.'),
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Usuario')).toHaveAttribute('aria-invalid', 'true');
    expect(navigation.router.push).not.toHaveBeenCalled();
  });

  it('con demasiados intentos pide esperar', async () => {
    respondWith(429, { detail: 'Demasiadas solicitudes.' });
    renderWithProviders(<RegisterForm />);

    await fillAndSubmit('juan_99', VALID_PASSWORD);

    expect(await screen.findByText(/Respirá hondo/)).toBeInTheDocument();
  });

  it('con datos válidos crea la cuenta, guarda la sesión y va a la página inicial', async () => {
    const sent = vi.fn();
    server.use(
      http.post(REGISTER_URL, async ({ request }) => {
        sent(await request.json());
        return HttpResponse.json(CREATED_USER, { status: 201 });
      }),
    );
    const { queryClient } = renderWithProviders(<RegisterForm />);

    await fillAndSubmit('juan_99', VALID_PASSWORD);

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/'));
    expect(sent).toHaveBeenCalledWith({ username: 'juan_99', password: VALID_PASSWORD });
    // El encabezado se entera de la sesión nueva sin volver a pedirla.
    expect(queryClient.getQueryData(SESSION_QUERY_KEY)).toEqual(CREATED_USER);
  });

  it('al crear la cuenta vuelve a la página de next', async () => {
    respondWith(201, CREATED_USER);
    navigation.searchParams = new URLSearchParams({ next: '/grupos' });
    renderWithProviders(<RegisterForm />);

    await fillAndSubmit('juan_99', VALID_PASSWORD);

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/grupos'));
  });

  it('ignora un next que apunta a otro sitio', async () => {
    respondWith(201, CREATED_USER);
    navigation.searchParams = new URLSearchParams({ next: '//ejemplo.com' });
    renderWithProviders(<RegisterForm />);

    await fillAndSubmit('juan_99', VALID_PASSWORD);

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/'));
  });
});
