// A failure the caller can act on: the message reaches the support tool.
export const fail = (status, message, cause) => Object.assign(new Error(message, { cause }), { status });
