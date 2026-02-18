import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import api from '../services/api';

interface SensorReading {
  id: string;
  device_id: string;
  soil_moisture: number;
  temperature: number;
  humidity: number;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  ph: number;
  light_intensity: number;
  rainfall: number;
  timestamp: string;
}

interface SensorState {
  currentReadings: SensorReading | null;
  historicalData: SensorReading[];
  loading: boolean;
  error: string | null;
  lastUpdated: string | null;
}

const initialState: SensorState = {
  currentReadings: null,
  historicalData: [],
  loading: false,
  error: null,
  lastUpdated: null,
};

export const fetchCurrentReadings = createAsyncThunk(
  'sensors/fetchCurrent',
  async (deviceId: string = 'default', { rejectWithValue }) => {
    try {
      const response = await api.get(`/sensors/current?device_id=${deviceId}`);
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch sensor data');
    }
  }
);

export const fetchHistoricalData = createAsyncThunk(
  'sensors/fetchHistorical',
  async (
    params: { deviceId?: string; hours?: number; limit?: number } = {},
    { rejectWithValue }
  ) => {
    try {
      const { deviceId = 'default', hours = 24, limit = 100 } = params;
      const response = await api.get(
        `/sensors/history?device_id=${deviceId}&hours=${hours}&limit=${limit}`
      );
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch historical data');
    }
  }
);

const sensorSlice = createSlice({
  name: 'sensors',
  initialState,
  reducers: {
    updateReading: (state, action: PayloadAction<SensorReading>) => {
      state.currentReadings = action.payload;
      state.lastUpdated = new Date().toISOString();
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchCurrentReadings.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchCurrentReadings.fulfilled, (state, action) => {
        state.loading = false;
        state.currentReadings = action.payload;
        state.lastUpdated = new Date().toISOString();
      })
      .addCase(fetchCurrentReadings.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(fetchHistoricalData.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchHistoricalData.fulfilled, (state, action) => {
        state.loading = false;
        state.historicalData = action.payload;
      })
      .addCase(fetchHistoricalData.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      });
  },
});

export const { updateReading, clearError } = sensorSlice.actions;
export default sensorSlice.reducer;
