const LEVELS = { error: 0, warn: 1, info: 2 };

function createLogger(level = 'info') {
    if (!Object.hasOwn(LEVELS, level)) {
        throw new Error(`LOG_LEVEL deve ser um destes: ${Object.keys(LEVELS).join(', ')}`);
    }

    const write = (messageLevel, stream) => (message) => {
        if (LEVELS[messageLevel] > LEVELS[level]) return;
        stream.write(`${new Date().toISOString()} ${messageLevel.toUpperCase()} ${message}\n`);
    };

    return {
        error: write('error', process.stderr),
        warn: write('warn', process.stderr),
        info: write('info', process.stdout)
    };
}

module.exports = { createLogger };
