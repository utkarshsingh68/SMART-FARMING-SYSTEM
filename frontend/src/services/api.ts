import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Sensor API
export const sensorApi = {
  getCurrentReadings: (deviceId?: string) =>
    api.get(`/sensors/current${deviceId ? `?device_id=${deviceId}` : ''}`),
  
  getHistoricalData: (params: { deviceId?: string; hours?: number; limit?: number }) =>
    api.get('/sensors/history', { params }),
  
  getSensorStats: (deviceId?: string, hours: number = 24) =>
    api.get(`/sensors/stats${deviceId ? `?device_id=${deviceId}` : ''}`, { params: { hours } }),
};

// Irrigation API
export const irrigationApi = {
  getStatus: () => api.get('/irrigation/status'),
  
  control: (action: 'start' | 'stop', zone: number, durationMinutes?: number) =>
    api.post('/irrigation/control', { action, zone, duration_minutes: durationMinutes }),
  
  getLogs: (limit: number = 50) => api.get(`/irrigation/logs?limit=${limit}`),
  
  getSchedules: () => api.get('/irrigation/schedules'),
  
  createSchedule: (schedule: any) => api.post('/irrigation/schedules', schedule),
  
  updateSchedule: (id: string, schedule: any) => api.put(`/irrigation/schedules/${id}`, schedule),
  
  deleteSchedule: (id: string) => api.delete(`/irrigation/schedules/${id}`),
};

// Prediction API
export const predictionApi = {
  getIrrigationPrediction: (sensorData: any) =>
    api.post('/predictions/irrigation', sensorData),
  
  getCropRecommendation: (sensorData: any) =>
    api.post('/predictions/crop', sensorData),
  
  getFertilizerRecommendation: (sensorData: any) =>
    api.post('/predictions/fertilizer', sensorData),
  
  getSoilHealth: (sensorData: any) =>
    api.post('/predictions/soil-health', sensorData),
  
  getYieldPrediction: (data: any) =>
    api.post('/predictions/yield', data),
  
  getPredictionHistory: (type?: string, limit: number = 50) =>
    api.get('/predictions/history', { params: { type, limit } }),
};

// Chatbot API
export const chatbotApi = {
  sendMessage: (message: string, sessionId?: string) =>
    api.post('/chatbot/message', { message, session_id: sessionId }),
  
  getHistory: (sessionId: string, limit: number = 50) =>
    api.get(`/chatbot/history/${sessionId}?limit=${limit}`),
  
  getSuggestions: () => api.get('/chatbot/suggestions'),
};

// Analytics API
export const analyticsApi = {
  getDashboardStats: () => api.get('/analytics/dashboard'),
  
  getSensorTrends: (params: { metric: string; period: string; deviceId?: string }) =>
    api.get('/analytics/trends', { params }),
  
  getAlerts: (limit: number = 20) => api.get(`/analytics/alerts?limit=${limit}`),
  
  getReports: (type: string, startDate: string, endDate: string) =>
    api.get('/analytics/reports', { params: { type, start_date: startDate, end_date: endDate } }),
};

// Device API
export const deviceApi = {
  getAll: () => api.get('/devices'),
  
  getById: (deviceId: string) => api.get(`/devices/${deviceId}`),
  
  register: (data: { device_id: string; name: string; type: string }) =>
    api.post('/devices/register', data),
  
  update: (deviceId: string, data: any) => api.put(`/devices/${deviceId}`, data),
  
  delete: (deviceId: string) => api.delete(`/devices/${deviceId}`),
  
  sendCommand: (deviceId: string, command: any) =>
    api.post(`/devices/${deviceId}/command`, command),
};

export default api;
