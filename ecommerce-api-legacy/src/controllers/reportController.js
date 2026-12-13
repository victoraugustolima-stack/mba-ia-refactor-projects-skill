function createReportController({ financialReportModel }) {
    return {
        getFinancialReport: () => financialReportModel.getRevenueByCourse()
    };
}

module.exports = { createReportController };
