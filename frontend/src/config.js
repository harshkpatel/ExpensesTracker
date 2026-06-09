const config = {
    apiUrl: process.env.REACT_APP_API_URL || 'http://localhost:8000/api',
    endpoints: {
        expenses: '/expenses',
        categories: '/categories',
        analytics: '/analytics/summary',
        scanReceipt: '/receipts/parse'
    }
};

export default config;
