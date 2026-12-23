import { setupServer } from 'msw/node';

// Servidor de MSW compartido por los tests. Cada test agrega sus handlers con `server.use`.
export const server = setupServer();
