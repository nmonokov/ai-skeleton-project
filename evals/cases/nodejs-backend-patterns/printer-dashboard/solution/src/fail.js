export const fail = (status, message, cause) => Object.assign(new Error(message, { cause }), { status });
