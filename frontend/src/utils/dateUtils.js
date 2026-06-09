const DATE_ONLY_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

export function parseDateOnly(value) {
  if (!value) return null;
  if (value instanceof Date) return value;

  if (DATE_ONLY_PATTERN.test(value)) {
    const [year, month, day] = value.split('-').map(Number);
    return new Date(year, month - 1, day);
  }

  return new Date(value);
}

export function formatDateOnly(value, options) {
  const date = parseDateOnly(value);
  return date ? date.toLocaleDateString(undefined, options) : '';
}

export function getYearFromDateOnly(value) {
  return parseDateOnly(value)?.getFullYear();
}

export function compareDateDesc(left, right) {
  return parseDateOnly(right) - parseDateOnly(left);
}

export function todayDateInputValue(today = new Date()) {
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, '0');
  const day = String(today.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}
