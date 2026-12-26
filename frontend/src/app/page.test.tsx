import { render, screen } from '@testing-library/react';
import Home from './page';

describe('Página inicial', () => {
  it('avisa que los grupos llegan pronto, con algo de humor', () => {
    render(<Home />);

    expect(screen.getByRole('heading', { level: 1, name: 'Tus grupos' })).toBeInTheDocument();
    expect(screen.getByText(/quién tiene tu taladro/i)).toBeInTheDocument();
  });
});
