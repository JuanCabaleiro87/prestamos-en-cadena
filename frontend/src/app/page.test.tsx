import { render, screen } from '@testing-library/react';
import Home from './page';

describe('Página inicial', () => {
  it('muestra el nombre del proyecto y de qué se trata', () => {
    render(<Home />);

    expect(
      screen.getByRole('heading', { level: 1, name: 'Préstamos en cadena' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/quién tiene tu taladro/i)).toBeInTheDocument();
  });
});
