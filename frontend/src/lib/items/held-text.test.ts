import { heldText } from './item';

describe('heldText', () => {
  const lent = (days: number) => ({
    name: 'Taladro',
    holder: { username: 'mati' },
    held_days: days,
  });

  it('sin contador no dice nada', () => {
    expect(heldText({ ...lent(0), held_days: null })).toBeNull();
  });

  it('con menos de un día dice que lo tiene desde hoy', () => {
    expect(heldText(lent(0))).toBe('mati lo tiene desde hoy');
  });

  it('cuenta un día en singular', () => {
    expect(heldText(lent(1))).toBe('mati lleva 1 día con tu Taladro');
  });

  it('cuenta los días', () => {
    expect(heldText(lent(47))).toBe('mati lleva 47 días con tu Taladro');
  });

  it('desde los 60 días suma el remate', () => {
    expect(heldText(lent(59))).toBe('mati lleva 59 días con tu Taladro');
    expect(heldText(lent(60))).toBe(
      'mati lleva 60 días con tu Taladro. ¿Lo estará cuidando o ya lo adoptó?',
    );
  });
});
