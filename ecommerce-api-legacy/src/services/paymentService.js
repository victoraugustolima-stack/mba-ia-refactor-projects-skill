const { PAYMENT_STATUS } = require('../models/paymentModel');

const APPROVED_CARD_PREFIX = '4';

// Simula o gateway: ponto único a substituir quando houver integração real.
function createPaymentService() {
    return {
        authorize: (cardNumber) => (
            cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED
        )
    };
}

module.exports = { createPaymentService };
