import { del, get, patch, post } from './httpClient';

export async function listCategories(options = {}) {
  const includeProtected = options.includeProtected ?? true;
  const data = await get(`/categories?limit=1000&include_protected=${includeProtected}`);
  return data.items || [];
}

export function createCategory(category) {
  return post('/categories', category);
}

export function updateCategory(id, category) {
  return patch(`/categories/${id}`, category);
}

export function deleteCategory(id) {
  return del(`/categories/${id}`);
}
