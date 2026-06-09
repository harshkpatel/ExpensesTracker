import { normalizeAnalyticsSummary } from './analyticsApi';

test('normalizes analytics summary responses for the UI', () => {
  const summary = normalizeAnalyticsSummary({
    total_expenses: 125.5,
    currency: 'CAD',
    category_breakdown: [{ category: 'Groceries', total: 70 }],
    monthly_trend: [{ month: '2026-06', total: 125.5 }],
    weekly_trend: [{ week: '2026-W23', total: 40 }],
    daily_trend: [{ date: '2026-06-09', total: 15 }],
    recent_expenses: [{ id: 1, description: 'FreshCo', amount: 70 }],
    optimization_suggestions: ['Cook more at home'],
  });

  expect(summary).toEqual({
    totalExpenses: 125.5,
    currency: 'CAD',
    categoryBreakdown: [{ category: 'Groceries', total: 70 }],
    monthlyTrend: [{ month: '2026-06', total: 125.5 }],
    weeklyTrends: [{ week: '2026-W23', total: 40 }],
    dailyData: [{ date: '2026-06-09', total: 15 }],
    recentExpenses: [{ id: 1, description: 'FreshCo', amount: 70 }],
    optimizationSuggestions: ['Cook more at home'],
  });
});

test('normalizes missing analytics fields to stable defaults', () => {
  expect(normalizeAnalyticsSummary()).toEqual({
    totalExpenses: 0,
    currency: 'CAD',
    categoryBreakdown: [],
    monthlyTrend: [],
    weeklyTrends: [],
    dailyData: [],
    recentExpenses: [],
    optimizationSuggestions: [],
  });
});
