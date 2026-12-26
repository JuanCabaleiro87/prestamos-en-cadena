import { resolveRedirect, safeNext } from './redirect';

describe('resolveRedirect', () => {
  it('lleva a ingresar, con la página pedida como destino, a quien no tiene sesión', () => {
    expect(resolveRedirect('/grupos', false)).toBe('/ingresar?next=%2Fgrupos');
  });

  it('conserva la query de la página pedida', () => {
    expect(resolveRedirect('/grupos?orden=nombre', false)).toBe(
      '/ingresar?next=%2Fgrupos%3Forden%3Dnombre',
    );
  });

  it('desde la página inicial lleva a ingresar sin destino', () => {
    expect(resolveRedirect('/', false)).toBe('/ingresar');
  });

  it.each(['/ingresar', '/registro'])('deja entrar a %s sin sesión', (path) => {
    expect(resolveRedirect(path, false)).toBeNull();
  });

  it.each(['/ingresar', '/registro', '/ingresar?next=%2Fgrupos'])(
    'con sesión, %s lleva a la página inicial',
    (path) => {
      expect(resolveRedirect(path, true)).toBe('/');
    },
  );

  it.each(['/', '/grupos'])('con sesión deja pasar a %s', (path) => {
    expect(resolveRedirect(path, true)).toBeNull();
  });
});

describe('safeNext', () => {
  it.each(['/grupos', '/grupos?orden=nombre'])('acepta la ruta interna %s', (next) => {
    expect(safeNext(next)).toBe(next);
  });

  it.each([null, '', 'grupos', '//ejemplo.com', '/\\ejemplo.com', 'https://ejemplo.com'])(
    'cambia %s por la página inicial',
    (next) => {
      expect(safeNext(next)).toBe('/');
    },
  );
});
