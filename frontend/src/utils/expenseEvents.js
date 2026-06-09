const target = new EventTarget();
const EVENT_NAME = 'expenseChanged';

export function emitExpenseChanged() {
  target.dispatchEvent(new Event(EVENT_NAME));
}

export function onExpenseChanged(callback) {
  target.addEventListener(EVENT_NAME, callback);
  return () => target.removeEventListener(EVENT_NAME, callback);
}
