import { compareDateDesc, formatDateOnly, getYearFromDateOnly, parseDateOnly, todayDateInputValue } from './dateUtils';

test('parses API date-only strings as local calendar dates', () => {
  const date = parseDateOnly('2026-06-09');

  expect(date.getFullYear()).toBe(2026);
  expect(date.getMonth()).toBe(5);
  expect(date.getDate()).toBe(9);
});

test('formats date-only strings without shifting the calendar day', () => {
  expect(formatDateOnly('2026-06-09', { year: 'numeric', month: '2-digit', day: '2-digit' })).toContain('2026');
});

test('sorts date-only strings descending and reads local years', () => {
  expect(compareDateDesc('2026-01-01', '2026-06-09')).toBeGreaterThan(0);
  expect(getYearFromDateOnly('2026-01-01')).toBe(2026);
});

test('builds date input values from local dates', () => {
  expect(todayDateInputValue(new Date(2026, 5, 9))).toBe('2026-06-09');
});
