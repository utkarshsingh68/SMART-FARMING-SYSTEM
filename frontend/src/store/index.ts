import { configureStore } from '@reduxjs/toolkit';
import authReducer from './authSlice';
import sensorReducer from './sensorSlice';
import irrigationReducer from './irrigationSlice';
import deviceReducer from './deviceSlice';
import notificationReducer from './notificationSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    sensors: sensorReducer,
    irrigation: irrigationReducer,
    devices: deviceReducer,
    notifications: notificationReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: false,
    }),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
