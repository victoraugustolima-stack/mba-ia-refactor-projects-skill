const express = require('express');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createFinancialReportModel } = require('./models/financialReportModel');
const { hashPassword } = require('./services/passwordService');
const { createPaymentService } = require('./services/paymentService');
const { createCheckoutService } = require('./services/checkoutService');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createReportController } = require('./controllers/reportController');
const { createUserController } = require('./controllers/userController');
const { createRequireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');
const { createRoutes } = require('./routes');

function createApp({ settings, database, logger, paymentService = createPaymentService() }) {
    const userModel = createUserModel(database);
    const checkoutService = createCheckoutService({
        database,
        userModel,
        courseModel: createCourseModel(database),
        enrollmentModel: createEnrollmentModel(database),
        paymentModel: createPaymentModel(database),
        auditLogModel: createAuditLogModel(database),
        paymentService,
        hashPassword,
        logger
    });

    const app = express();
    app.use(express.json());
    app.use(createRoutes({
        checkoutController: createCheckoutController({ checkoutService }),
        reportController: createReportController({ financialReportModel: createFinancialReportModel(database) }),
        userController: createUserController({ userModel }),
        requireAdmin: createRequireAdmin(settings.adminToken)
    }));
    app.use(createErrorHandler(logger));
    return app;
}

module.exports = { createApp };
