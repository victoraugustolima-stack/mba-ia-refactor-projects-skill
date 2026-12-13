const { PAYMENT_STATUS } = require('./paymentModel');

const TABLES = [
    `CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        pass TEXT NOT NULL
    )`,
    `CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        price REAL NOT NULL,
        active INTEGER NOT NULL
    )`,
    // Excluir um usuário preserva a matrícula e o pagamento, sem apontar para um id inexistente.
    `CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        course_id INTEGER NOT NULL REFERENCES courses(id)
    )`,
    `CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER NOT NULL UNIQUE REFERENCES enrollments(id),
        amount REAL NOT NULL,
        status TEXT NOT NULL
    )`,
    'CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT NOT NULL, created_at DATETIME NOT NULL)',
    'CREATE INDEX IF NOT EXISTS idx_enrollments_user ON enrollments(user_id)',
    'CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments(course_id)'
];

const SEED_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br', password: '123' };

async function seed(conn, passwordHash) {
    await conn.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [SEED_USER.name, SEED_USER.email, passwordHash]);
    await conn.run("INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)");
    await conn.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
    await conn.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, ?)', [PAYMENT_STATUS.PAID]);
}

async function initializeSchema(database, hashPassword) {
    const passwordHash = await hashPassword(SEED_USER.password);
    await database.transaction(async (tx) => {
        for (const statement of TABLES) await tx.run(statement);
        const existingCourse = await tx.get('SELECT id FROM courses LIMIT 1');
        if (!existingCourse) await seed(tx, passwordHash);
    });
}

module.exports = { initializeSchema };
