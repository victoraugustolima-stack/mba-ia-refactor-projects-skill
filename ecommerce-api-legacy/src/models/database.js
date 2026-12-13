const sqlite3 = require('sqlite3');
const { DatabaseError } = require('../utils/errors');

const DEFAULT_ERROR_MESSAGE = 'Erro DB';

// Converte os callbacks do driver em promises. `errorMessage` é o texto que pode chegar ao cliente;
// o erro original segue em `cause`, só para o log.
function createExecutor(connection) {
    const call = (method, sql, params, errorMessage) => new Promise((resolve, reject) => {
        connection[method](sql, params, function (err, result) {
            if (err) return reject(new DatabaseError(errorMessage, { cause: err }));
            resolve(method === 'run' ? { lastID: this.lastID, changes: this.changes } : result);
        });
    });

    return {
        run: (sql, params = [], errorMessage = DEFAULT_ERROR_MESSAGE) => call('run', sql, params, errorMessage),
        get: (sql, params = [], errorMessage = DEFAULT_ERROR_MESSAGE) => call('get', sql, params, errorMessage),
        all: (sql, params = [], errorMessage = DEFAULT_ERROR_MESSAGE) => call('all', sql, params, errorMessage)
    };
}

function connect(path) {
    return new Promise((resolve, reject) => {
        const connection = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(connection)));
    });
}

async function openDatabase(path) {
    const executor = createExecutor(await connect(path));
    await executor.run('PRAGMA foreign_keys = ON');

    // A conexão é única: a fila impede que uma consulta de outra requisição entre no meio de uma transação.
    let lastTask = Promise.resolve();
    const enqueue = (task) => {
        const result = lastTask.then(task);
        lastTask = result.then(() => undefined, () => undefined);
        return result;
    };

    const runInTransaction = async (work) => {
        await executor.run('BEGIN IMMEDIATE');
        try {
            const result = await work(executor);
            await executor.run('COMMIT');
            return result;
        } catch (err) {
            await executor.run('ROLLBACK');
            throw err;
        }
    };

    return {
        run: (...args) => enqueue(() => executor.run(...args)),
        get: (...args) => enqueue(() => executor.get(...args)),
        all: (...args) => enqueue(() => executor.all(...args)),
        // Dentro de `work`, use apenas o executor recebido: chamar `database` ali travaria a fila.
        transaction: (work) => enqueue(() => runInTransaction(work))
    };
}

module.exports = { openDatabase };
