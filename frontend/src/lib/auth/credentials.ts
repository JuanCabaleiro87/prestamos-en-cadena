import { z } from 'zod';

// Las mismas reglas y mensajes que el dominio del backend (`domain/users.py`): acá solo
// evitan un viaje a la API. Si cambian allá, cambian acá.
export const USERNAME_MIN = 3;
export const USERNAME_MAX = 20;
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;

const USERNAME_MESSAGE = `El usuario tiene que tener entre ${USERNAME_MIN} y ${USERNAME_MAX} caracteres, y solo letras sin acentos, números o guión bajo.`;
const PASSWORD_MESSAGE = `La contraseña tiene que tener entre ${PASSWORD_MIN} y ${PASSWORD_MAX} caracteres.`;

export const registerSchema = z.object({
  username: z
    .string()
    .trim()
    .min(USERNAME_MIN, USERNAME_MESSAGE)
    .max(USERNAME_MAX, USERNAME_MESSAGE)
    // En JavaScript, \w es exactamente [A-Za-z0-9_], como en el backend.
    .regex(/^\w+$/, USERNAME_MESSAGE),
  password: z.string().min(PASSWORD_MIN, PASSWORD_MESSAGE).max(PASSWORD_MAX, PASSWORD_MESSAGE),
});

export type RegisterInput = z.infer<typeof registerSchema>;

// El ingreso no repite las reglas del registro: solo pide que los campos no estén vacíos.
export const loginSchema = z.object({
  username: z.string().trim().min(1, 'Ingresá tu usuario.'),
  password: z.string().min(1, 'Ingresá tu contraseña.'),
});

export type LoginInput = z.infer<typeof loginSchema>;
