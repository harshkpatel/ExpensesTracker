import { navigation } from './components/Navbar';

test('defines the primary app navigation', () => {
  expect(navigation.map((item) => item.href)).toEqual([
    '/',
    '/expenses',
    '/categories',
    '/analytics',
    '/receipts/scan',
    '/settings',
  ]);
});
