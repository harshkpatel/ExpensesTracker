import { get, post } from './httpClient';

export function exportData() {
  return get('/export');
}

export function importData(data) {
  return post('/import', data);
}
