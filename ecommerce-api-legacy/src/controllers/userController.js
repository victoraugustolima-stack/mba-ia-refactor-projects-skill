const { NotFoundError } = require('../utils/errors');

function createUserController({ userModel }) {
    return {
        async remove(req) {
            const removed = await userModel.remove(req.params.id);
            if (!removed) throw new NotFoundError('Usuário não encontrado');
        }
    };
}

module.exports = { createUserController };
