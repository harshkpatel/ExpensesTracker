import React, { useRef, useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { exportData, importData } from '../api/settingsApi';

function Settings() {
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);
  const fileInputRef = useRef(null);

  const handleExport = async () => {
    try {
      setError(null);
      const data = await exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'expenses-data.json';
      link.click();
      window.URL.revokeObjectURL(url);
      setMessage('Export created.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleImport = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    try {
      setError(null);
      const text = await file.text();
      await importData(JSON.parse(text));
      setMessage('Import completed.');
    } catch (err) {
      setError(err.message);
    } finally {
      event.target.value = '';
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h2 className="text-2xl font-bold text-gray-900">Settings</h2>
      {error && <div className="bg-red-50 text-red-700 border border-red-200 rounded-md p-3">{error}</div>}
      {message && <div className="bg-green-50 text-green-700 border border-green-200 rounded-md p-3">{message}</div>}

      <div className="bg-white p-6 rounded-lg shadow-sm">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Data Management</h3>
        <div className="space-y-4">
          <button onClick={handleExport} className="btn-primary inline-flex items-center w-full justify-center">
            <Download className="h-5 w-5 mr-2" />
            Export Data
          </button>
          <button onClick={() => fileInputRef.current?.click()} className="btn-secondary inline-flex items-center w-full justify-center">
            <Upload className="h-5 w-5 mr-2" />
            Import Data
          </button>
          <input ref={fileInputRef} type="file" accept=".json" onChange={handleImport} className="hidden" />
        </div>
      </div>

      <div className="bg-white p-6 rounded-lg shadow-sm">
        <h3 className="text-lg font-medium text-gray-900 mb-4">About</h3>
        <p className="text-gray-600">
          This local-first tracker uses the modular API, CAD defaults, and an editable receipt review flow before saving scanned expenses.
        </p>
      </div>
    </div>
  );
}

export default Settings;
