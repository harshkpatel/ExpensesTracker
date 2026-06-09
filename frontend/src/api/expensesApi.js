import { del, get, patch, post } from './httpClient';

function toQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '' && value !== 'all') {
      search.set(key, value);
    }
  });
  return search.toString();
}

export async function listExpenses(params = {}) {
  const query = toQuery({ limit: 10000, ...params });
  const data = await get(`/expenses${query ? `?${query}` : ''}`);
  return data.items || [];
}

export function createExpense(expense) {
  return post('/expenses', expense);
}

export function updateExpense(id, expense) {
  return patch(`/expenses/${id}`, expense);
}

export function deleteExpense(id) {
  return del(`/expenses/${id}`);
}
