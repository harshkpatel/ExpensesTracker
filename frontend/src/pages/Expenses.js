import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Pencil, Trash2, ChevronLeft, ChevronRight } from 'lucide-react';
import { createExpense, deleteExpense, listExpenses, updateExpense } from '../api/expensesApi';
import { listCategories } from '../api/categoriesApi';
import { emitExpenseChanged } from '../utils/expenseEvents';
import { compareDateDesc, formatDateOnly, getYearFromDateOnly, todayDateInputValue } from '../utils/dateUtils';

const emptyForm = () => ({
  amount: '',
  category_id: '',
  description: '',
  date: todayDateInputValue(),
});

function Expenses() {
  const [expenses, setExpenses] = useState([]);
  const [categories, setCategories] = useState([]);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingExpense, setEditingExpense] = useState(null);
  const [formData, setFormData] = useState(emptyForm());
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(15);
  const [yearFilter, setYearFilter] = useState('all');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [expenseData, categoryData] = await Promise.all([
        listExpenses(),
        listCategories({ includeProtected: true }),
      ]);
      setExpenses(expenseData);
      setCategories(categoryData);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const availableYears = useMemo(() => {
    return Array.from(new Set(expenses.map((expense) => getYearFromDateOnly(expense.date)).filter(Boolean)))
      .sort((a, b) => b - a);
  }, [expenses]);

  const filteredExpenses = useMemo(() => {
    return expenses
      .filter((expense) => yearFilter === 'all' || getYearFromDateOnly(expense.date) === Number(yearFilter))
      .sort((a, b) => compareDateDesc(a.date, b.date));
  }, [expenses, yearFilter]);

  const totalPages = Math.max(1, Math.ceil(filteredExpenses.length / itemsPerPage));
  const currentExpenses = filteredExpenses.slice((currentPage - 1) * itemsPerPage, currentPage * itemsPerPage);

  useEffect(() => {
    setCurrentPage(1);
  }, [itemsPerPage, yearFilter]);

  const closeModal = () => {
    setIsModalOpen(false);
    setEditingExpense(null);
    setFormData(emptyForm());
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const payload = {
      amount: Number(formData.amount),
      currency: 'CAD',
      description: formData.description,
      date: formData.date,
      category_id: formData.category_id ? Number(formData.category_id) : null,
    };

    try {
      if (editingExpense) {
        await updateExpense(editingExpense.id, payload);
      } else {
        await createExpense(payload);
      }
      closeModal();
      emitExpenseChanged();
      fetchData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleEdit = (expense) => {
    setEditingExpense(expense);
    setFormData({
      amount: String(expense.amount),
      category_id: expense.category_id ? String(expense.category_id) : '',
      description: expense.description || '',
      date: expense.date,
    });
    setIsModalOpen(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this expense?')) return;
    try {
      await deleteExpense(id);
      emitExpenseChanged();
      fetchData();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-4">
        <h2 className="text-2xl font-bold text-gray-900">Expenses</h2>
        <div className="flex flex-wrap items-center gap-4">
          <select value={yearFilter} onChange={(event) => setYearFilter(event.target.value)} className="input-field">
            <option value="all">All Years</option>
            {availableYears.map((year) => <option key={year} value={year}>{year}</option>)}
          </select>
          <select value={itemsPerPage} onChange={(event) => setItemsPerPage(Number(event.target.value))} className="input-field">
            <option value={15}>15</option>
            <option value={25}>25</option>
            <option value={50}>50</option>
            <option value={100}>100</option>
          </select>
          <button onClick={() => setIsModalOpen(true)} className="btn-primary inline-flex items-center">
            <Plus className="h-5 w-5 mr-2" />
            Add Expense
          </button>
        </div>
      </div>

      {error && <div className="bg-red-50 text-red-700 border border-red-200 rounded-md p-3">{error}</div>}

      {isLoading ? (
        <div className="bg-white rounded-lg p-6 text-center text-gray-500">Loading expenses...</div>
      ) : (
        <div className="bg-white shadow-sm rounded-lg overflow-hidden">
          <div className="border-b border-gray-200 bg-gray-50 py-2 px-4 text-sm text-gray-500">
            Showing {filteredExpenses.length} expenses
          </div>
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Category</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Description</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Amount</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {currentExpenses.map((expense) => (
                <tr key={expense.id}>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatDateOnly(expense.date)}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{expense.category?.name || 'Uncategorized'}</td>
                  <td className="px-6 py-4 text-sm text-gray-500">{expense.description}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">${Number(expense.amount).toFixed(2)} CAD</td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <button onClick={() => handleEdit(expense)} className="text-blue-600 hover:text-blue-900 mr-4" aria-label="Edit expense">
                      <Pencil className="h-5 w-5" />
                    </button>
                    <button onClick={() => handleDelete(expense.id)} className="text-red-600 hover:text-red-900" aria-label="Delete expense">
                      <Trash2 className="h-5 w-5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {filteredExpenses.length === 0 && <div className="p-6 text-center text-gray-500">No expenses yet.</div>}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-between bg-white border rounded-lg px-4 py-3">
          <button disabled={currentPage === 1} onClick={() => setCurrentPage((page) => page - 1)} className="btn-secondary inline-flex items-center">
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span className="text-sm text-gray-600">Page {currentPage} of {totalPages}</span>
          <button disabled={currentPage === totalPages} onClick={() => setCurrentPage((page) => page + 1)} className="btn-secondary inline-flex items-center">
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      )}

      {isModalOpen && (
        <div className="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg p-6 max-w-md w-full">
            <h3 className="text-lg font-medium text-gray-900 mb-4">{editingExpense ? 'Edit Expense' : 'Add Expense'}</h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <input type="number" step="0.01" required placeholder="Amount" value={formData.amount} onChange={(event) => setFormData({ ...formData, amount: event.target.value })} className="input-field" />
              <select value={formData.category_id} onChange={(event) => setFormData({ ...formData, category_id: event.target.value })} className="input-field">
                <option value="">Uncategorized</option>
                {categories.filter((category) => category.name !== 'Uncategorized').map((category) => (
                  <option key={category.id} value={category.id}>{category.name}</option>
                ))}
              </select>
              <input type="text" required placeholder="Description" value={formData.description} onChange={(event) => setFormData({ ...formData, description: event.target.value })} className="input-field" />
              <input type="date" required value={formData.date} onChange={(event) => setFormData({ ...formData, date: event.target.value })} className="input-field" />
              <div className="flex justify-end space-x-3">
                <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">{editingExpense ? 'Update' : 'Add'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Expenses;
