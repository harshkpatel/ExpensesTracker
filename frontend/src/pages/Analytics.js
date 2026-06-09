import React, { useCallback, useEffect, useState } from 'react';
import { getAnalyticsSummary } from '../api/analyticsApi';
import { onExpenseChanged } from '../utils/expenseEvents';
import { formatDateOnly } from '../utils/dateUtils';

function Analytics() {
  const [timeRange, setTimeRange] = useState('week');
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchSummary = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      setSummary(await getAnalyticsSummary(timeRange));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [timeRange]);

  useEffect(() => {
    fetchSummary();
    return onExpenseChanged(fetchSummary);
  }, [fetchSummary]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Analytics</h1>
        <select value={timeRange} onChange={(event) => setTimeRange(event.target.value)} className="input-field max-w-xs">
          <option value="week">Last 7 Days</option>
          <option value="month">Last 30 Days</option>
          <option value="year">Last 12 Months</option>
          <option value="all">All Time</option>
        </select>
      </div>

      {error && <div className="bg-red-50 text-red-700 border border-red-200 rounded-md p-3">{error}</div>}
      {loading && <div className="text-center p-4 text-gray-500">Loading analytics...</div>}

      {summary && !loading && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Panel title="Total Spent">
              <div className="text-2xl font-bold">${summary.totalExpenses.toFixed(2)} {summary.currency}</div>
            </Panel>
            <Panel title="Categories">
              <div className="text-2xl font-bold">{summary.categoryBreakdown.length}</div>
            </Panel>
            <Panel title="Transactions">
              <div className="text-2xl font-bold">{summary.recentExpenses.length}</div>
            </Panel>
          </div>

          <Panel title="Category Breakdown">
            <div className="space-y-3">
              {summary.categoryBreakdown.map((item) => (
                <div key={`${item.category_id}-${item.category}`} className="flex items-center justify-between">
                  <span>{item.category}</span>
                  <span className="font-medium">${Number(item.total).toFixed(2)}</span>
                </div>
              ))}
              {summary.categoryBreakdown.length === 0 && <p className="text-gray-500">No data for this period.</p>}
            </div>
          </Panel>

          <Panel title="Daily Trend">
            <div className="space-y-2">
              {summary.dailyData.map((day) => (
                <div key={day.date} className="grid grid-cols-[120px_1fr_90px] gap-3 items-center text-sm">
                  <span>{formatDateOnly(day.date)}</span>
                  <div className="h-2 bg-gray-100 rounded">
                    <div className="h-2 bg-blue-500 rounded" style={{ width: `${barWidth(day.total, summary.dailyData)}%` }} />
                  </div>
                  <span className="text-right">${Number(day.total).toFixed(2)}</span>
                </div>
              ))}
              {summary.dailyData.length === 0 && <p className="text-gray-500">No daily trend data.</p>}
            </div>
          </Panel>

          <Panel title="Suggestions">
            <ul className="space-y-2 text-sm text-gray-600">
              {summary.optimizationSuggestions.map((suggestion, index) => <li key={index}>{suggestion}</li>)}
            </ul>
          </Panel>
        </>
      )}
    </div>
  );
}

function Panel({ title, children }) {
  return (
    <section className="bg-white p-5 rounded-lg shadow-sm border border-gray-100">
      <h2 className="text-lg font-semibold mb-4">{title}</h2>
      {children}
    </section>
  );
}

function barWidth(value, rows) {
  const max = Math.max(...rows.map((row) => Number(row.total)), 1);
  return Math.max(4, (Number(value) / max) * 100);
}

export default Analytics;
