class ValidationError extends Error {}

class PaymentDeniedError extends Error {}

class AccessDeniedError extends Error {}

class NotFoundError extends Error {}

class DatabaseError extends Error {}

module.exports = { ValidationError, PaymentDeniedError, AccessDeniedError, NotFoundError, DatabaseError };
