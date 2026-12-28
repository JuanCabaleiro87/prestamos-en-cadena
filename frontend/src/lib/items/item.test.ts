import { itemSchema } from './item';

const valid = {
  name: 'Taladro',
  description: '',
  category: 'herramientas',
  image_url: '',
  requires_approval: true,
};

function errorsFor(values: Partial<typeof valid>) {
  const result = itemSchema.safeParse({ ...valid, ...values });
  return result.success ? {} : result.error.flatten().fieldErrors;
}

describe('itemSchema', () => {
  it('acepta un objeto válido y le quita los espacios', () => {
    const result = itemSchema.parse({ ...valid, name: '  Taladro ', description: ' Con mecha ' });

    expect(result).toEqual({ ...valid, name: 'Taladro', description: 'Con mecha' });
  });

  it.each(['a', 'a'.repeat(61), '   '])('rechaza el nombre %j', (name) => {
    expect(errorsFor({ name }).name).toEqual([
      'El nombre del objeto tiene que tener entre 2 y 60 caracteres.',
    ]);
  });

  it('rechaza una descripción de más de 300 caracteres', () => {
    expect(errorsFor({ description: 'a'.repeat(301) }).description).toEqual([
      'La descripción puede tener hasta 300 caracteres.',
    ]);
  });

  it('pide una categoría', () => {
    expect(errorsFor({ category: '' }).category).toEqual(['Elegí una categoría.']);
  });

  it.each(['', '   ', 'https://example.com/a.jpg', 'http://fotos.example.com/b.png'])(
    'acepta la imagen %j',
    (image_url) => {
      expect(errorsFor({ image_url }).image_url).toBeUndefined();
    },
  );

  it.each([
    'example.com/a.jpg',
    'ftp://example.com/a.jpg',
    'javascript:alert(1)',
    'https://',
    `https://example.com/${'a'.repeat(500)}`,
  ])('rechaza la imagen %j', (image_url) => {
    expect(errorsFor({ image_url }).image_url).toEqual([
      'La imagen tiene que ser una dirección http o https de hasta 500 caracteres.',
    ]);
  });
});
