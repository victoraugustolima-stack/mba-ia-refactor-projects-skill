const DEFAULT_PORT = 3000;
const MAX_PORT = 65535;

function parsePort(value) {
    if (!value) return DEFAULT_PORT;
    const port = Number(value);
    if (!Number.isInteger(port) || port < 0 || port > MAX_PORT) {
        throw new Error('PORT deve ser um número inteiro entre 0 e 65535');
    }
    return port;
}

function loadSettings(env = process.env) {
    return {
        port: parsePort(env.PORT),
        databasePath: env.DATABASE_PATH || ':memory:',
        adminToken: env.ADMIN_TOKEN || null,
        logLevel: env.LOG_LEVEL || 'info'
    };
}

module.exports = { loadSettings };
