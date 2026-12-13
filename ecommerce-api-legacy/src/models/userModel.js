function createUserModel(database) {
    return {
        findByEmail: (email, conn = database) => conn.get('SELECT id FROM users WHERE email = ?', [email]),

        async create({ name, email, passwordHash }, conn = database) {
            const { lastID } = await conn.run(
                'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
                [name, email, passwordHash],
                'Erro ao criar usuário'
            );
            return lastID;
        },

        async remove(id) {
            const { changes } = await database.run('DELETE FROM users WHERE id = ?', [id]);
            return changes > 0;
        }
    };
}

module.exports = { createUserModel };
