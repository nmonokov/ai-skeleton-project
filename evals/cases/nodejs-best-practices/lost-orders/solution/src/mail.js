import { post } from './post.js';

export const sendMail = (to, text) => post(`${process.env.MAIL_URL}/send`, { to, text });
