import { render, screen } from '@testing-library/react';
import { AuthSwitchLink } from './auth-switch-link';

const navigation = vi.hoisted(() => ({ searchParams: new URLSearchParams() }));
vi.mock('next/navigation', () => ({ useSearchParams: () => navigation.searchParams }));

describe('AuthSwitchLink', () => {
  beforeEach(() => {
    navigation.searchParams = new URLSearchParams();
  });

  it('sin next, enlaza a la otra pantalla tal cual', () => {
    render(<AuthSwitchLink href="/registro">Creá una</AuthSwitchLink>);

    expect(screen.getByRole('link', { name: 'Creá una' })).toHaveAttribute('href', '/registro');
  });

  it('con next, lo conserva al pasar a la otra pantalla', () => {
    navigation.searchParams = new URLSearchParams({ next: '/grupos?orden=nombre' });

    render(<AuthSwitchLink href="/ingresar">Ingresá</AuthSwitchLink>);

    expect(screen.getByRole('link', { name: 'Ingresá' })).toHaveAttribute(
      'href',
      `/ingresar?next=${encodeURIComponent('/grupos?orden=nombre')}`,
    );
  });
});
