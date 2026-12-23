// @vitest-environment node
// Corre en Node, como el proxy de Next. En jsdom, TextEncoder devuelve un Uint8Array de otro
// realm y jose no lo reconoce como clave.
import { SignJWT } from 'jose';
import { hasValidSession } from './session';

const SECRET = 'un-secreto-de-prueba-de-32-caracteres';

async function sign(secret: string, expiresAt: Date): Promise<string> {
  return new SignJWT({ sub: '0193f0c6-7b3a-7000-8000-000000000000' })
    .setProtectedHeader({ alg: 'HS256' })
    .setIssuedAt()
    .setExpirationTime(expiresAt)
    .sign(new TextEncoder().encode(secret));
}

const tomorrow = () => new Date(Date.now() + 24 * 60 * 60 * 1000);
const yesterday = () => new Date(Date.now() - 24 * 60 * 60 * 1000);

describe('hasValidSession', () => {
  it('acepta un token firmado con el secreto y vigente', async () => {
    expect(await hasValidSession(await sign(SECRET, tomorrow()), SECRET)).toBe(true);
  });

  it('rechaza un token vencido', async () => {
    expect(await hasValidSession(await sign(SECRET, yesterday()), SECRET)).toBe(false);
  });

  it('rechaza un token firmado con otro secreto', async () => {
    const token = await sign('otro-secreto-de-prueba-de-32-caracteres', tomorrow());

    expect(await hasValidSession(token, SECRET)).toBe(false);
  });

  it.each([undefined, '', 'no-es-un-jwt'])('rechaza %s', async (token) => {
    expect(await hasValidSession(token, SECRET)).toBe(false);
  });

  it('sin secreto configurado trata a todos como sin sesión', async () => {
    expect(await hasValidSession(await sign(SECRET, tomorrow()), undefined)).toBe(false);
  });
});
