const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

const UNKNOWN_STUDENT = 'Unknown';

const serializeReport = (courses) => courses.map(({ title, revenue, students }) => ({
    course: title,
    revenue,
    students: students.map(({ name, amountPaid }) => ({ student: name ?? UNKNOWN_STUDENT, paid: amountPaid }))
}));

function createRoutes({ checkoutController, reportController, userController, requireAdmin }) {
    const router = Router();

    router.post('/api/checkout', asyncHandler(async (req, res) => {
        const enrollmentId = await checkoutController.create(req);
        res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    }));

    router.get('/api/admin/financial-report', requireAdmin, asyncHandler(async (req, res) => {
        res.json(serializeReport(await reportController.getFinancialReport()));
    }));

    router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
        await userController.remove(req);
        res.send('Usuário deletado');
    }));

    return router;
}

module.exports = { createRoutes };
