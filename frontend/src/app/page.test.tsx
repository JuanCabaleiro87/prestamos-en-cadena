import { screen } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { renderWithProviders } from '@/test/render';
import { server } from '@/test/server';
import Home from './page';

describe('Página inicial', () => {
  it('muestra mis grupos', async () => {
    server.use(http.get('/api/groups', () => HttpResponse.json([])));
    renderWithProviders(<Home />);

    expect(screen.getByRole('heading', { level: 1, name: 'Tus grupos' })).toBeInTheDocument();
    expect(await screen.findByText(/todavía no tenés grupos/i)).toBeInTheDocument();
  });
});
