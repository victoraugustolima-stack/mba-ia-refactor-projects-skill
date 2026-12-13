const { STATUS_CODES } = require('http');
const {
    ValidationError, PaymentDeniedError, AccessDeniedError, NotFoundError, DatabaseError
} = require('../utils/errors');

const STATUS_BY_ERROR = new Map([
    [ValidationError, 400],
    [PaymentDeniedError, 400],
    [AccessDeniedError, 403],
    [NotFoundError, 404],
    [DatabaseError, 500]
]);

function toResponse(err) {
    const knownStatus = STATUS_BY_ERROR.get(err.constructor);
    if (knownStatus) return { status: knownStatus, message: err.message };

    // Erros do próprio Express e do body-parser (JSON malformado, URL inválida, corpo grande demais).
    if (err.status >= 400 && err.status < 500) return { status: err.status, message: STATUS_CODES[err.status] };

    return { status: 500, message: 'Erro interno' };
}

function createErrorHandler(logger) {
    return (err, req, res, next) => {
        if (res.headersSent) return next(err);

        const { status, message } = toResponse(err);
        if (status >= 500) {
            logger.error(`${req.method} ${req.path} falhou: ${err.stack}${err.cause ? `\nCausa: ${err.cause.message}` : ''}`);
        }
        res.status(status).send(message);
    };
}

module.exports = { createErrorHandler };
