const { randomBytes, scrypt } = require('crypto');
const { promisify } = require('util');

const scryptAsync = promisify(scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;

async function hashPassword(password) {
    const salt = randomBytes(SALT_BYTES);
    const key = await scryptAsync(password, salt, KEY_BYTES);
    return `scrypt$${salt.toString('hex')}$${key.toString('hex')}`;
}

module.exports = { hashPassword };
