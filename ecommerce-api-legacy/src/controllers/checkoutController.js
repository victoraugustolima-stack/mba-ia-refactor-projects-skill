const { ValidationError } = require('../utils/errors');

const isTextOrNumber = (value) => typeof value === 'string' || typeof value === 'number';

// Traduz os nomes do contrato (usr, eml, pwd, c_id, card) para os nomes internos.
function parseCheckout(body) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = body || {};

    if (!name || !email || !courseId || !cardNumber) throw new ValidationError('Bad Request');
    if (![name, email, courseId].every(isTextOrNumber)) throw new ValidationError('Bad Request');
    if (typeof cardNumber !== 'string') throw new ValidationError('Bad Request');
    if (password !== undefined && password !== null && typeof password !== 'string') {
        throw new ValidationError('Bad Request');
    }

    return { name: String(name), email: String(email), password, courseId, cardNumber };
}

function createCheckoutController({ checkoutService }) {
    return {
        create: (req) => checkoutService.checkout(parseCheckout(req.body))
    };
}

module.exports = { createCheckoutController };
