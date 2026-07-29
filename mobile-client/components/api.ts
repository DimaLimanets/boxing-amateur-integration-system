import axios from 'axios';

// REPLACE THIS WITH YOUR COMPUTER'S LOCAL IP ADDRESS (e.g., '1192.168.1.50')
// You can find your IP on Windows by typing 'ipconfig' into a command prompt
const LOCAL_COMPUTER_IP = '192.168.1.50'; 

const API_BASE_URL = `http://${LOCAL_COMPUTER_IP}:8000`;

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000, // Strict 5-second network safety timeout
  headers: {
    'Content-Type': 'application/json',
  },
});

// Structural service calls mapping directly to your Python backend routes
export const boxingServices = {
  // 1. Fetch system operational check status
  checkStatus: async () => {
    const response = await api.get('/');
    return response.data;
  },

  // 2. Fetch automated calendar compliance alerts
  getComplianceScan: async () => {
    const response = await api.get('/compliance/scan-expirations');
    return response.data;
  },

  // 3. Post a fair algorithmic matchmaking query request
  findFairMatches: async (weightKg: number, maxWeightDiff: number = 2.0) => {
    const response = await api.get('/matchmake/find-pairs', {
      params: { weight_kg: weightKg, max_weight_diff: maxWeightDiff }
    });
    return response.data;
  }
};

export default api;
