function createEnrollmentModel(database) {
    return {
        async create({ userId, courseId }, conn = database) {
            const { lastID } = await conn.run(
                'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
                [userId, courseId],
                'Erro Matrícula'
            );
            return lastID;
        }
    };
}

module.exports = { createEnrollmentModel };
