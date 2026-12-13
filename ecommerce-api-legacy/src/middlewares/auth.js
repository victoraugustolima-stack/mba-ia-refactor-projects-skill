const { createHash, timingSafeEqual } = require('crypto');
const { AccessDeniedError } = require('../utils/errors');

const digest = (value) => createHash('sha256').update(value).digest();

// Sem ADMIN_TOKEN as rotas continuam abertas, como os clientes atuais usam; o boot registra um aviso.
function createRequireAdmin(adminToken) {
    if (!adminToken) return (req, res, next) => next();

    const expected = digest(adminToken);
    return (req, res, next) => {
        const authorized = timingSafeEqual(digest(req.get('X-Admin-Token') || ''), expected);
        next(authorized ? undefined : new AccessDeniedError('Acesso negado'));
    };
}

module.exports = { createRequireAdmin };
