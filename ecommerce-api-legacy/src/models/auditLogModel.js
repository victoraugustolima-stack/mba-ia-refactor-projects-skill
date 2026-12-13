function createAuditLogModel(database) {
    return {
        create: (action, conn = database) => conn.run(
            "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
            [action]
        )
    };
}

module.exports = { createAuditLogModel };
