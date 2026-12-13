const { PAYMENT_STATUS } = require('./paymentModel');

const REPORT_QUERY = `
    SELECT c.id AS courseId, c.title, e.id AS enrollmentId, u.name AS studentName,
           COALESCE(p.amount, 0) AS amountPaid,
           SUM(CASE WHEN p.status = ? THEN p.amount ELSE 0 END) OVER (PARTITION BY c.id) AS revenue
    FROM courses c
    LEFT JOIN enrollments e ON e.course_id = c.id
    LEFT JOIN users u ON u.id = e.user_id
    LEFT JOIN payments p ON p.enrollment_id = e.id
    ORDER BY c.id, e.id`;

function groupByCourse(rows) {
    const courses = new Map();
    for (const row of rows) {
        if (!courses.has(row.courseId)) {
            courses.set(row.courseId, { title: row.title, revenue: row.revenue, students: [] });
        }
        if (row.enrollmentId !== null) {
            courses.get(row.courseId).students.push({ name: row.studentName, amountPaid: row.amountPaid });
        }
    }
    return [...courses.values()];
}

function createFinancialReportModel(database) {
    return {
        getRevenueByCourse: async () => groupByCourse(await database.all(REPORT_QUERY, [PAYMENT_STATUS.PAID]))
    };
}

module.exports = { createFinancialReportModel };
