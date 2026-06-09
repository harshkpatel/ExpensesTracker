import React, { useEffect, useState } from 'react';
import { Plus, Pencil, Trash2 } from 'lucide-react';
import { createCategory, deleteCategory, listCategories, updateCategory } from '../api/categoriesApi';

const emptyForm = { name: '', description: '' };

function Categories() {
  const [categories, setCategories] = useState([]);
  const [formData, setFormData] = useState(emptyForm);
  const [editingCategory, setEditingCategory] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [error, setError] = useState(null);

  const fetchCategories = async () => {
    try {
      setError(null);
      setCategories(await listCategories({ includeProtected: true }));
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    fetchCategories();
  }, []);

  const openCreate = () => {
    setEditingCategory(null);
    setFormData(emptyForm);
    setIsModalOpen(true);
  };

  const openEdit = (category) => {
    setEditingCategory(category);
    setFormData({ name: category.name, description: category.description || '' });
    setIsModalOpen(true);
  };

  const closeModal = () => {
    setIsModalOpen(false);
    setEditingCategory(null);
    setFormData(emptyForm);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    try {
      if (editingCategory) {
        await updateCategory(editingCategory.id, formData);
      } else {
        await createCategory(formData);
      }
      closeModal();
      fetchCategories();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (category) => {
    if (!window.confirm(`Delete ${category.name}? Expenses will move to Uncategorized.`)) return;
    try {
      await deleteCategory(category.id);
      fetchCategories();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-bold">Categories</h1>
        <button onClick={openCreate} className="btn-primary inline-flex items-center">
          <Plus className="h-5 w-5 mr-2" />
          Add Category
        </button>
      </div>

      {error && <div className="bg-red-50 text-red-700 border border-red-200 rounded-md p-3">{error}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {categories.map((category) => (
          <div key={category.id} className="bg-white p-4 rounded-lg shadow-sm border flex justify-between items-start">
            <div>
              <div className="font-medium text-gray-900">{category.name}</div>
              <div className="text-sm text-gray-500">{category.description}</div>
              {category.is_protected && <div className="text-xs text-gray-400 mt-1">Protected</div>}
            </div>
            <div className="flex gap-2">
              <button disabled={category.is_protected} onClick={() => openEdit(category)} className="text-blue-600 disabled:text-gray-300" aria-label="Edit category">
                <Pencil className="h-5 w-5" />
              </button>
              <button disabled={category.is_protected} onClick={() => handleDelete(category)} className="text-red-600 disabled:text-gray-300" aria-label="Delete category">
                <Trash2 className="h-5 w-5" />
              </button>
            </div>
          </div>
        ))}
      </div>

      {isModalOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4">
          <div className="bg-white p-6 rounded-lg max-w-md w-full">
            <h2 className="text-xl font-bold mb-4">{editingCategory ? 'Edit Category' : 'Add Category'}</h2>
            <form onSubmit={handleSubmit} className="space-y-4">
              <input value={formData.name} onChange={(event) => setFormData({ ...formData, name: event.target.value })} className="input-field" placeholder="Name" required />
              <input value={formData.description} onChange={(event) => setFormData({ ...formData, description: event.target.value })} className="input-field" placeholder="Description" />
              <div className="flex justify-end space-x-2">
                <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">{editingCategory ? 'Save' : 'Add'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Categories;
