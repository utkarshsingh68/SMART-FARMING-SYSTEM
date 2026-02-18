import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import api from '../services/api';

interface Device {
  id: string;
  device_id: string;
  name: string;
  type: string;
  status: 'online' | 'offline' | 'error';
  firmware_version: string;
  last_seen: string;
  battery_level?: number;
  wifi_rssi?: number;
}

interface DeviceState {
  devices: Device[];
  selectedDevice: Device | null;
  loading: boolean;
  error: string | null;
}

const initialState: DeviceState = {
  devices: [],
  selectedDevice: null,
  loading: false,
  error: null,
};

export const fetchDevices = createAsyncThunk(
  'devices/fetchAll',
  async (_, { rejectWithValue }) => {
    try {
      const response = await api.get('/devices');
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch devices');
    }
  }
);

export const registerDevice = createAsyncThunk(
  'devices/register',
  async (data: { device_id: string; name: string; type: string }, { rejectWithValue }) => {
    try {
      const response = await api.post('/devices/register', data);
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to register device');
    }
  }
);

export const updateDevice = createAsyncThunk(
  'devices/update',
  async (data: { deviceId: string; updates: Partial<Device> }, { rejectWithValue }) => {
    try {
      const response = await api.put(`/devices/${data.deviceId}`, data.updates);
      return response.data;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to update device');
    }
  }
);

const deviceSlice = createSlice({
  name: 'devices',
  initialState,
  reducers: {
    selectDevice: (state, action: PayloadAction<string>) => {
      state.selectedDevice = state.devices.find((d) => d.id === action.payload) || null;
    },
    updateDeviceStatus: (state, action: PayloadAction<{ id: string; status: Device['status'] }>) => {
      const device = state.devices.find((d) => d.id === action.payload.id);
      if (device) {
        device.status = action.payload.status;
      }
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchDevices.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchDevices.fulfilled, (state, action) => {
        state.loading = false;
        state.devices = action.payload;
      })
      .addCase(fetchDevices.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(registerDevice.fulfilled, (state, action) => {
        state.devices.push(action.payload);
      })
      .addCase(updateDevice.fulfilled, (state, action) => {
        const index = state.devices.findIndex((d) => d.id === action.payload.id);
        if (index >= 0) {
          state.devices[index] = action.payload;
        }
      });
  },
});

export const { selectDevice, updateDeviceStatus, clearError } = deviceSlice.actions;
export default deviceSlice.reducer;
