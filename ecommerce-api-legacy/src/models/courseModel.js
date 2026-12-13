function createCourseModel(database) {
    return {
        findActive: (id) => database.get('SELECT id, price FROM courses WHERE id = ? AND active = 1', [id])
    };
}

module.exports = { createCourseModel };
