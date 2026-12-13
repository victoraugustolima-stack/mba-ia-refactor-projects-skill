const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

function createPaymentModel(database) {
    return {
        create: ({ enrollmentId, amount, status }, conn = database) => conn.run(
            'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollmentId, amount, status],
            'Erro Pagamento'
        )
    };
}

module.exports = { createPaymentModel, PAYMENT_STATUS };
