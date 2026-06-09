import { get } from './httpClient';

export function normalizeAnalyticsSummary(data = {}) {
  return {
    totalExpenses: data.total_expenses || 0,
    currency: data.currency || 'CAD',
    categoryBreakdown: data.category_breakdown || [],
    monthlyTrend: data.monthly_trend || [],
    weeklyTrends: data.weekly_trend || [],
    dailyData: data.daily_trend || [],
    recentExpenses: data.recent_expenses || [],
    optimizationSuggestions: data.optimization_suggestions || [],
  };
}

export async function getAnalyticsSummary(timeRange = 'month') {
  const data = await get(`/analytics/summary?time_range=${timeRange}`);
  return normalizeAnalyticsSummary(data);
}
