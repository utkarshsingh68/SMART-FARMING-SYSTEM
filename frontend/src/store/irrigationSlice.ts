import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import api from '../services/api';

interface IrrigationZone {
  zone: number;
  is_active: boolean;
  start_time: string | null;
  duration_minutes: number | null;
  mode: 'manual' | 'automatic';
}

interface IrrigationSchedule {
  id: string;
  zone: number;
  start_time: string;
  duration_minutes: number;
  days_of_week: number[];
  enabled: boolean;
}

interface IrrigationLog {
  id: string;
  zone: number;
  action: string;
  timestamp: string;
  duration_minutes: number;
  triggered_by: string;
}

interface IrrigationState {
  zones: IrrigationZone[];
  schedules: IrrigationSchedule[];
  logs: IrrigationLog[];
  loading: boolean;
  error: string | null;
}

const initialState: IrrigationState = {
  zones: [],
  schedules: [],
  logs: [],
  loading: false,
  error: null,
};

export const fetchIrrigationStatus = createAsyncThunk(
  'irrigation/fetchStatus',
  async (_, { rejectWithValue }) => {
    try {
      const response = await api.get('/irrigation/status');
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch irrigation status');
    }
  }
);

export const startIrrigation = createAsyncThunk(
  'irrigation/start',
  async (
    params: { zone: number; duration_minutes: number },
    { rejectWithValue }
  ) => {
    try {
      const response = await api.post('/irrigation/control', {
        action: 'start',
        zone: params.zone,
        duration_minutes: params.duration_minutes,
      });
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to start irrigation');
    }
  }
);

export const stopIrrigation = createAsyncThunk(
  'irrigation/stop',
  async (zone: number, { rejectWithValue }) => {
    try {
      const response = await api.post('/irrigation/control', {
        action: 'stop',
        zone: zone,
      });
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to stop irrigation');
    }
  }
);

export const fetchIrrigationLogs = createAsyncThunk(
  'irrigation/fetchLogs',
  async (limit: number = 50, { rejectWithValue }) => {
    try {
      const response = await api.get(`/irrigation/logs?limit=${limit}`);
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch logs');
    }
  }
);

const irrigationSlice = createSlice({
  name: 'irrigation',
  initialState,
  reducers: {
    updateZoneStatus: (state, action: PayloadAction<IrrigationZone>) => {
      const index = state.zones.findIndex((z) => z.zone === action.payload.zone);
      if (index >= 0) {
        state.zones[index] = action.payload;
      }
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchIrrigationStatus.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchIrrigationStatus.fulfilled, (state, action) => {
        state.loading = false;
        state.zones = action.payload.zones || [];
      })
      .addCase(fetchIrrigationStatus.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(startIrrigation.pending, (state) => {
        state.loading = true;
      })
      .addCase(startIrrigation.fulfilled, (state, action) => {
        state.loading = false;
      })
      .addCase(startIrrigation.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(stopIrrigation.fulfilled, (state, action) => {
        state.loading = false;
      })
      .addCase(fetchIrrigationLogs.fulfilled, (state, action) => {
        state.logs = action.payload;
      });
  },
});

export const { updateZoneStatus, clearError } = irrigationSlice.actions;
export default irrigationSlice.reducer;
