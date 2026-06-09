import React, { useEffect, useState } from 'react';
import { Camera, Check, Plus, Trash2, Upload } from 'lucide-react';
import { listCategories } from '../api/categoriesApi';
import { createExpenseFromReceipt, parseReceipt } from '../api/receiptsApi';
import { emitExpenseChanged } from '../utils/expenseEvents';
import { todayDateInputValue } from '../utils/dateUtils';

function ScanReceipt() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [isParsing, setIsParsing] = useState(false);
  const [parseResult, setParseResult] = useState(null);
  const [categories, setCategories] = useState([]);
  const [draft, setDraft] = useState(null);
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    listCategories({ includeProtected: true })
      .then(setCategories)
      .catch((err) => setError(err.message));
  }, []);

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];
    setFile(selectedFile || null);
    setParseResult(null);
    setDraft(null);
    setItems([]);
    setMessage(null);
    if (selectedFile) {
      const reader = new FileReader();
      reader.onloadend = () => setPreview(reader.result);
      reader.readAsDataURL(selectedFile);
    } else {
      setPreview(null);
    }
  };

  const handleParse = async () => {
    if (!file) return;
    try {
      setIsParsing(true);
      setError(null);
      const result = await parseReceipt(file);
      setParseResult(result);
      setDraft({
        ...result.draft_expense,
        date: result.draft_expense.date || todayDateInputValue(),
        category_id: result.draft_expense.category_id || '',
      });
      setItems(result.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsParsing(false);
    }
  };

  const updateItem = (index, key, value) => {
    setItems((current) => current.map((item, idx) => idx === index ? { ...item, [key]: value } : item));
  };

  const addItem = () => {
    setItems((current) => [...current, { name: '', quantity: '', amount: '', raw_text: '' }]);
  };

  const removeItem = (index) => {
    setItems((current) => current.filter((_, idx) => idx !== index));
  };

  const handleSave = async (event) => {
    event.preventDefault();
    try {
      setError(null);
      await createExpenseFromReceipt(parseResult.receipt_id, {
        ...draft,
        amount: Number(draft.amount),
        currency: 'CAD',
        category_id: draft.category_id ? Number(draft.category_id) : null,
      });
      emitExpenseChanged();
      setMessage('Receipt expense saved.');
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h2 className="text-2xl font-bold text-gray-900">Scan Receipt</h2>
      {error && <div className="bg-red-50 text-red-700 border border-red-200 rounded-md p-3">{error}</div>}
      {message && <div className="bg-green-50 text-green-700 border border-green-200 rounded-md p-3">{message}</div>}

      <div className="bg-white p-6 rounded-lg shadow-sm">
        <label className="flex flex-col items-center justify-center w-full min-h-64 border-2 border-gray-300 border-dashed rounded-lg cursor-pointer bg-gray-50 hover:bg-gray-100">
          {preview ? (
            <img src={preview} alt="Receipt preview" className="max-h-56 object-contain p-4" />
          ) : (
            <div className="flex flex-col items-center justify-center p-8 text-center">
              <Upload className="w-8 h-8 mb-4 text-gray-500" />
              <p className="mb-2 text-sm text-gray-500"><span className="font-semibold">Click to upload</span> receipt image</p>
              <p className="text-xs text-gray-500">PNG, JPG or JPEG</p>
            </div>
          )}
          <input type="file" className="hidden" accept="image/*" onChange={handleFileChange} />
        </label>
        {file && (
          <div className="mt-4 flex justify-center">
            <button onClick={handleParse} disabled={isParsing} className="btn-primary inline-flex items-center">
              <Camera className="h-5 w-5 mr-2" />
              {isParsing ? 'Parsing...' : 'Parse Receipt'}
            </button>
          </div>
        )}
      </div>

      {draft && (
        <form onSubmit={handleSave} className="bg-white p-6 rounded-lg shadow-sm space-y-6">
          <div>
            <h3 className="text-lg font-medium text-gray-900">Review Before Saving</h3>
            <p className="text-sm text-gray-500">
              Parser: {parseResult.parser_name} ({Math.round((parseResult.confidence || 0) * 100)}% confidence)
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input type="number" step="0.01" required value={draft.amount} onChange={(event) => setDraft({ ...draft, amount: event.target.value })} className="input-field" placeholder="Amount" />
            <input value="CAD" disabled className="input-field bg-gray-100" />
            <input type="date" required value={draft.date} onChange={(event) => setDraft({ ...draft, date: event.target.value })} className="input-field" />
            <select value={draft.category_id || ''} onChange={(event) => setDraft({ ...draft, category_id: event.target.value })} className="input-field">
              <option value="">Uncategorized</option>
              {categories.filter((category) => category.name !== 'Uncategorized').map((category) => (
                <option key={category.id} value={category.id}>{category.name}</option>
              ))}
            </select>
            <input value={draft.description} onChange={(event) => setDraft({ ...draft, description: event.target.value })} className="input-field md:col-span-2" placeholder="Description" />
          </div>

          <div>
            <div className="flex items-center justify-between mb-3">
              <h4 className="font-medium text-gray-900">Parsed Items</h4>
              <button type="button" onClick={addItem} className="btn-secondary inline-flex items-center">
                <Plus className="h-4 w-4 mr-2" />
                Add Item
              </button>
            </div>
            <div className="space-y-2">
              {items.map((item, index) => (
                <div key={index} className="grid grid-cols-12 gap-2">
                  <input value={item.name || ''} onChange={(event) => updateItem(index, 'name', event.target.value)} className="input-field col-span-5" placeholder="Item" />
                  <input value={item.quantity || ''} onChange={(event) => updateItem(index, 'quantity', event.target.value)} className="input-field col-span-2" placeholder="Qty" />
                  <input type="number" step="0.01" value={item.amount || ''} onChange={(event) => updateItem(index, 'amount', event.target.value)} className="input-field col-span-3" placeholder="Amount" />
                  <button type="button" onClick={() => removeItem(index)} className="text-red-600 col-span-2 inline-flex justify-center items-center" aria-label="Remove item">
                    <Trash2 className="h-5 w-5" />
                  </button>
                </div>
              ))}
              {items.length === 0 && <p className="text-sm text-gray-500">No item rows were detected. You can still save the receipt expense.</p>}
            </div>
          </div>

          <div className="flex justify-end">
            <button type="submit" className="btn-primary inline-flex items-center">
              <Check className="h-5 w-5 mr-2" />
              Save Expense
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

export default ScanReceipt;
