import React, { useEffect, useState } from 'react';
import { BarChart3, CalendarIcon, CircleDollarSign, TrendingUpIcon } from 'lucide-react';
import { getAnalyticsSummary } from '../api/analyticsApi';
import { onExpenseChanged } from '../utils/expenseEvents';
import { formatDateOnly } from '../utils/dateUtils';

function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchSummary = async () => {
    try {
      setLoading(true);
      setError(null);
      setSummary(await getAnalyticsSummary('month'));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSummary();
    return onExpenseChanged(fetchSummary);
  }, []);

  if (loading) {
    return <div className="flex items-center justify-center h-64 text-gray-600">Loading dashboard data...</div>;
  }

  if (error) {
    return <div className="bg-red-50 text-red-700 border border-red-200 rounded-md p-3">{error}</div>;
  }

  const topCategory = summary.categoryBreakdown[0] || { category: 'No data', total: 0 };
  const latestDay = summary.dailyData[summary.dailyData.length - 1];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard Overview</h1>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard icon={CircleDollarSign} label="Last 30 Days" value={`$${summary.totalExpenses.toFixed(2)} ${summary.currency}`} />
        <StatCard icon={BarChart3} label="Top Category" value={topCategory.category} subvalue={`$${Number(topCategory.total).toFixed(2)}`} />
        <StatCard icon={CalendarIcon} label="Tracked Days" value={String(summary.dailyData.length)} />
        <StatCard icon={TrendingUpIcon} label="Latest Day" value={latestDay ? `$${Number(latestDay.total).toFixed(2)}` : '$0.00'} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-white p-5 rounded-lg shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold mb-4">Category Breakdown</h2>
          <div className="space-y-3">
            {summary.categoryBreakdown.map((item) => (
              <div key={`${item.category_id}-${item.category}`} className="flex justify-between text-sm">
                <span>{item.category}</span>
                <span className="font-medium">${Number(item.total).toFixed(2)}</span>
              </div>
            ))}
            {summary.categoryBreakdown.length === 0 && <p className="text-gray-500">No category data yet.</p>}
          </div>
        </section>

        <section className="bg-white p-5 rounded-lg shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold mb-4">Recent Expenses</h2>
          <div className="space-y-3">
            {summary.recentExpenses.map((expense) => (
              <div key={expense.id} className="flex justify-between text-sm">
                <div>
                  <div className="font-medium">{expense.description || expense.category}</div>
                  <div className="text-gray-500">{formatDateOnly(expense.date)} · {expense.category}</div>
                </div>
                <span className="font-medium">${Number(expense.amount).toFixed(2)}</span>
              </div>
            ))}
            {summary.recentExpenses.length === 0 && <p className="text-gray-500">No recent expenses.</p>}
          </div>
        </section>
      </div>
    </div>
  );
}

function StatCard({ icon: Icon, label, value, subvalue }) {
  return (
    <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-100">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-sm text-gray-500 mb-1">{label}</p>
          <h3 className="text-xl font-bold text-gray-900">{value}</h3>
          {subvalue && <p className="text-xs text-gray-500 mt-1">{subvalue}</p>}
        </div>
        <div className="p-2 bg-blue-50 rounded-full">
          <Icon className="h-6 w-6 text-blue-500" />
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
