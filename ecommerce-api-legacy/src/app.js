const { loadSettings } = require('./config/settings');
const { createApp } = require('./createApp');
const { openDatabase } = require('./models/database');
const { initializeSchema } = require('./models/schema');
const { hashPassword } = require('./services/passwordService');
const { createLogger } = require('./utils/logger');

async function start() {
    const settings = loadSettings();
    const logger = createLogger(settings.logLevel);
    const database = await openDatabase(settings.databasePath);
    await initializeSchema(database, hashPassword);

    if (!settings.adminToken) {
        logger.warn('ADMIN_TOKEN não definido: relatório financeiro e exclusão de usuários estão sem proteção');
    }

    const server = createApp({ settings, database, logger }).listen(settings.port, () => {
        logger.info(`Frankenstein LMS rodando na porta ${server.address().port}...`);
    });
}

if (require.main === module) {
    start().catch((err) => {
        process.stderr.write(`Falha ao iniciar: ${err.stack}\n`);
        process.exitCode = 1;
    });
}
