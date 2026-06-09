import { get, post, postForm } from './httpClient';

export function parseReceipt(file) {
  const formData = new FormData();
  formData.append('file', file);
  return postForm('/receipts/parse', formData);
}

export function getReceipt(id) {
  return get(`/receipts/${id}`);
}

export function createExpenseFromReceipt(receiptId, draft) {
  return post(`/receipts/${receiptId}/expense`, draft);
}
