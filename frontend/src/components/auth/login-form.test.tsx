import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { SESSION_QUERY_KEY } from '@/lib/auth/use-session';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { LoginForm } from './login-form';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const navigation = vi.hoisted(() => ({
  router: { push: vi.fn(), refresh: vi.fn() },
  searchParams: new URLSearchParams(),
}));
vi.mock('next/navigation', () => ({
  useRouter: () => navigation.router,
  useSearchParams: () => navigation.searchParams,
}));

const LOGIN_URL = '/api/auth/login';
// Al azar en cada corrida: no hay contraseñas fijas en el código.
const PASSWORD = crypto.randomUUID();

const respondWith = (status: number, body: object) =>
  server.use(http.post(LOGIN_URL, () => HttpResponse.json(body, { status })));

const loggedIn = () =>
  respondWith(200, { id: '0193f0c6-7b3a-7000-8000-000000000001', username: 'juan_99' });

async function fillAndSubmit(username = 'juan_99', password = PASSWORD) {
  const user = userEvent.setup();
  if (username) await user.type(screen.getByLabelText('Usuario'), username);
  if (password) await user.type(screen.getByLabelText('Contraseña'), password);
  await user.click(screen.getByRole('button', { name: 'Ingresar' }));
}

describe('LoginForm', () => {
  beforeEach(() => {
    navigation.router.push.mockReset();
    navigation.router.refresh.mockReset();
    navigation.searchParams = new URLSearchParams();
  });

  it('pide usuario y contraseña sin llamar a la API', async () => {
    const requests = vi.fn();
    server.use(http.post(LOGIN_URL, requests));
    renderWithProviders(<LoginForm />);

    await fillAndSubmit('', '');

    expect(await screen.findByText('Ingresá tu usuario.')).toBeInTheDocument();
    expect(screen.getByText('Ingresá tu contraseña.')).toBeInTheDocument();
    expect(requests).not.toHaveBeenCalled();
  });

  it('con credenciales incorrectas muestra el error en el formulario', async () => {
    respondWith(401, { detail: 'Usuario o contraseña incorrectos.' });
    renderWithProviders(<LoginForm />);

    await fillAndSubmit();

    expect(await screen.findByRole('alert')).toHaveTextContent('Usuario o contraseña incorrectos.');
    expect(navigation.router.push).not.toHaveBeenCalled();
  });

  it('con demasiados intentos muestra un mensaje propio', async () => {
    respondWith(429, { detail: 'Demasiadas solicitudes.' });
    renderWithProviders(<LoginForm />);

    await fillAndSubmit();

    expect(await screen.findByRole('alert')).toHaveTextContent(/probá de nuevo en un minuto/);
  });

  it('al ingresar vuelve a la página de next', async () => {
    navigation.searchParams = new URLSearchParams({ next: '/grupos' });
    loggedIn();
    const { queryClient } = renderWithProviders(<LoginForm />);

    await fillAndSubmit();

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/grupos'));
    // El encabezado se entera de la sesión nueva sin volver a pedirla.
    expect(queryClient.getQueryData(SESSION_QUERY_KEY)).toMatchObject({ username: 'juan_99' });
  });

  it('sin next va a la página inicial', async () => {
    loggedIn();
    renderWithProviders(<LoginForm />);

    await fillAndSubmit();

    await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/'));
  });

  it.each(['https://otro-sitio.com', '//otro-sitio.com', '/\\otro-sitio.com'])(
    'ignora un next que apunta afuera (%s) y va a la página inicial',
    async (next) => {
      navigation.searchParams = new URLSearchParams({ next });
      loggedIn();
      renderWithProviders(<LoginForm />);

      await fillAndSubmit();

      await vi.waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith('/'));
    },
  );
});
