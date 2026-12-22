import { post } from './post.js';

export const sendToWarehouse = ({ id, sku, quantity }) =>
  post(`${process.env.WAREHOUSE_URL}/orders`, { reference: id, sku, quantity });
