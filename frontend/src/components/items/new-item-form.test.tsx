import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import { anItem, CATEGORIES, ITEM_ID } from './item-fixtures';
import { NewItemForm } from './new-item-form';

// vi.hoisted corre antes de los imports, así el doble existe cuando vi.mock lo pide.
const navigation = vi.hoisted(() => ({ router: { push: vi.fn() } }));
vi.mock('next/navigation', () => ({ useRouter: () => navigation.router }));

function withCategories() {
  server.use(http.get('/api/categories', () => HttpResponse.json(CATEGORIES)));
}

function capturePost() {
  const requests: unknown[] = [];
  server.use(
    http.post('/api/items', async ({ request }) => {
      requests.push(await request.json());
      return HttpResponse.json(anItem(), { status: 201 });
    }),
  );
  return requests;
}

describe('NewItemForm', () => {
  beforeEach(() => {
    navigation.router.push.mockReset();
    withCategories();
  });

  it('pide aprobación antes de prestar, salvo que se desmarque', async () => {
    renderWithProviders(<NewItemForm />);

    expect(
      await screen.findByRole('checkbox', { name: 'Pedir mi aprobación antes de prestarlo' }),
    ).toBeChecked();
  });

  it('muestra los errores junto a cada campo sin llamar a la API', async () => {
    const requests = capturePost();
    const user = userEvent.setup();
    renderWithProviders(<NewItemForm />);

    await user.type(await screen.findByLabelText('Nombre'), 'a');
    await user.type(screen.getByLabelText('Imagen (opcional)'), 'ftp://example.com/a.jpg');
    await user.click(screen.getByRole('button', { name: 'Cargar objeto' }));

    expect(
      await screen.findByText('El nombre del objeto tiene que tener entre 2 y 60 caracteres.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Elegí una categoría.')).toBeInTheDocument();
    expect(
      screen.getByText(
        'La imagen tiene que ser una dirección http o https de hasta 500 caracteres.',
      ),
    ).toBeInTheDocument();
    expect(requests).toEqual([]);
  });

  it('carga el objeto y lleva a su página', async () => {
    const requests = capturePost();
    const user = userEvent.setup();
    renderWithProviders(<NewItemForm />);

    await user.type(await screen.findByLabelText('Nombre'), ' Taladro ');
    await user.selectOptions(
      await screen.findByLabelText('Categoría'),
      await screen.findByRole('option', { name: 'Herramientas' }),
    );
    await user.click(screen.getByRole('button', { name: 'Cargar objeto' }));

    await vi.waitFor(() =>
      expect(navigation.router.push).toHaveBeenCalledWith(`/objetos/${ITEM_ID}`),
    );
    expect(requests).toEqual([
      {
        name: 'Taladro',
        description: null,
        category: 'herramientas',
        image_url: null,
        requires_approval: true,
      },
    ]);
  });

  it('manda todos los datos, también sin aprobación', async () => {
    const requests = capturePost();
    const user = userEvent.setup();
    renderWithProviders(<NewItemForm />);

    await user.type(await screen.findByLabelText('Nombre'), 'Rayuela');
    await user.type(screen.getByLabelText('Descripción (opcional)'), 'Primera edición');
    await user.selectOptions(
      screen.getByLabelText('Categoría'),
      await screen.findByRole('option', { name: 'Libros' }),
    );
    await user.type(screen.getByLabelText('Imagen (opcional)'), 'https://example.com/r.jpg');
    await user.click(
      screen.getByRole('checkbox', { name: 'Pedir mi aprobación antes de prestarlo' }),
    );
    await user.click(screen.getByRole('button', { name: 'Cargar objeto' }));

    await vi.waitFor(() =>
      expect(requests).toEqual([
        {
          name: 'Rayuela',
          description: 'Primera edición',
          category: 'libros',
          image_url: 'https://example.com/r.jpg',
          requires_approval: false,
        },
      ]),
    );
  });

  it('muestra el mensaje de la API si rechaza el objeto', async () => {
    server.use(
      http.post('/api/items', () =>
        HttpResponse.json(
          { detail: 'Esa categoría no existe: elegí una del listado.' },
          { status: 422 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<NewItemForm />);

    await user.type(await screen.findByLabelText('Nombre'), 'Taladro');
    await user.selectOptions(
      screen.getByLabelText('Categoría'),
      await screen.findByRole('option', { name: 'Otra' }),
    );
    await user.click(screen.getByRole('button', { name: 'Cargar objeto' }));

    expect(
      await screen.findByText('Esa categoría no existe: elegí una del listado.'),
    ).toBeInTheDocument();
  });
});
