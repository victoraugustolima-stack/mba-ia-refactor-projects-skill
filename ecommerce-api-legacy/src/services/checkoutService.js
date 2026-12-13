const { PAYMENT_STATUS } = require('../models/paymentModel');
const { NotFoundError, PaymentDeniedError, ValidationError } = require('../utils/errors');

function createCheckoutService({
    database, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentService, hashPassword, logger
}) {
    async function hashForNewUser({ email, password }) {
        if (await userModel.findByEmail(email)) return null;
        if (!password) throw new ValidationError('Bad Request');
        return hashPassword(password);
    }

    async function findOrCreateUser({ name, email, passwordHash }, tx) {
        const user = await userModel.findByEmail(email, tx);
        if (user) return user.id;
        // O usuário existia na primeira consulta e foi excluído antes da transação.
        if (!passwordHash) throw new NotFoundError('Usuário não encontrado');
        return userModel.create({ name, email, passwordHash }, tx);
    }

    async function checkout({ name, email, password, courseId, cardNumber }) {
        const course = await courseModel.findActive(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const passwordHash = await hashForNewUser({ email, password });

        const status = paymentService.authorize(cardNumber);
        if (status === PAYMENT_STATUS.DENIED) throw new PaymentDeniedError('Pagamento recusado');

        const { userId, enrollmentId } = await database.transaction(async (tx) => {
            const userId = await findOrCreateUser({ name, email, passwordHash }, tx);
            const enrollmentId = await enrollmentModel.create({ userId, courseId: course.id }, tx);
            await paymentModel.create({ enrollmentId, amount: course.price, status }, tx);
            await auditLogModel.create(`Checkout curso ${course.id} por ${userId}`, tx);
            return { userId, enrollmentId };
        });

        logger.info(`Checkout concluído matricula=${enrollmentId} usuario=${userId} curso=${course.id}`);
        return enrollmentId;
    }

    return { checkout };
}

module.exports = { createCheckoutService };
