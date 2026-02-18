import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Card,
  CardContent,
  CardHeader,
  Typography,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  Opacity,
  Thermostat,
  WaterDrop,
  Grass,
  BubbleChart,
  TrendingUp,
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area,
} from 'recharts';
import { RootState } from '../store';
import { fetchCurrentReadings, fetchHistoricalData } from '../store/sensorSlice';
import { fetchIrrigationStatus } from '../store/irrigationSlice';
import StatCard from '../components/StatCard';
import SensorCard from '../components/SensorCard';
import IrrigationControl from '../components/IrrigationControl';
import { startIrrigation, stopIrrigation } from '../store/irrigationSlice';

const Dashboard: React.FC = () => {
  const dispatch = useDispatch();
  const { currentReadings, historicalData, loading, error } = useSelector(
    (state: RootState) => state.sensors
  );
  const { zones } = useSelector((state: RootState) => state.irrigation);
  
  const [chartData, setChartData] = useState<any[]>([]);

  useEffect(() => {
    dispatch(fetchCurrentReadings('default') as any);
    dispatch(fetchHistoricalData({ hours: 24, limit: 48 }) as any);
    dispatch(fetchIrrigationStatus() as any);

    // Refresh data every minute
    const interval = setInterval(() => {
      dispatch(fetchCurrentReadings('default') as any);
    }, 60000);

    return () => clearInterval(interval);
  }, [dispatch]);

  useEffect(() => {
    if (historicalData.length > 0) {
      const formattedData = historicalData.map((reading: any) => ({
        time: new Date(reading.timestamp).toLocaleTimeString('en-US', {
          hour: '2-digit',
          minute: '2-digit',
        }),
        moisture: reading.soil_moisture,
        temperature: reading.temperature,
        humidity: reading.humidity,
      }));
      setChartData(formattedData.reverse());
    }
  }, [historicalData]);

  // Demo data for display when no real data available
  const demoReadings = {
    soilMoisture: currentReadings?.soil_moisture ?? 45,
    temperature: currentReadings?.temperature ?? 28,
    humidity: currentReadings?.humidity ?? 65,
    nitrogen: currentReadings?.nitrogen ?? 45,
    phosphorus: currentReadings?.phosphorus ?? 32,
    potassium: currentReadings?.potassium ?? 38,
    ph: currentReadings?.ph ?? 6.8,
    lightIntensity: currentReadings?.light_intensity ?? 25000,
  };

  const demoChartData = chartData.length > 0 ? chartData : [
    { time: '06:00', moisture: 42, temperature: 22, humidity: 70 },
    { time: '08:00', moisture: 40, temperature: 25, humidity: 65 },
    { time: '10:00', moisture: 38, temperature: 28, humidity: 60 },
    { time: '12:00', moisture: 35, temperature: 32, humidity: 55 },
    { time: '14:00', moisture: 33, temperature: 34, humidity: 50 },
    { time: '16:00', moisture: 45, temperature: 31, humidity: 55 },
    { time: '18:00', moisture: 48, temperature: 28, humidity: 62 },
    { time: '20:00', moisture: 47, temperature: 25, humidity: 68 },
  ];

  const defaultZones: any[] = [
    { zone: 1, isActive: false, mode: 'automatic' },
    { zone: 2, isActive: true, durationMinutes: 15, mode: 'manual' },
    { zone: 3, isActive: false, mode: 'automatic' },
    { zone: 4, isActive: false, mode: 'automatic' },
  ];
  
  // Map zones from store (snake_case) to component format (camelCase)
  const mappedZones = zones.length > 0 ? zones.map((z: any, index: number) => ({
    zone: z.zone ?? z.zone_id ?? index + 1,
    isActive: z.isActive ?? z.is_active ?? false,
    startTime: z.startTime ?? z.start_time,
    durationMinutes: z.durationMinutes ?? z.duration_minutes,
    mode: z.mode ?? 'automatic',
  })) : defaultZones;
  
  const demoZones: any[] = mappedZones;

  const handleStartIrrigation = (zone: number, duration: number) => {
    dispatch(startIrrigation({ zone, duration_minutes: duration }) as any);
  };

  const handleStopIrrigation = (zone: number) => {
    dispatch(stopIrrigation(zone) as any);
  };

  const handleToggleMode = (zone: number) => {
    // Toggle between manual and automatic mode
    console.log(`Toggle mode for zone ${zone}`);
  };

  if (loading && !currentReadings) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box className="fade-in">
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {/* Stat Cards */}
      <Grid container spacing={3} mb={3}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Soil Moisture"
            value={demoReadings.soilMoisture?.toFixed(1) || '--'}
            unit="%"
            icon={<Opacity />}
            trend={{ value: 5, direction: 'up' }}
            color="#2196f3"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Temperature"
            value={demoReadings.temperature?.toFixed(1) || '--'}
            unit="°C"
            icon={<Thermostat />}
            trend={{ value: 2, direction: 'down' }}
            color="#f44336"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Humidity"
            value={demoReadings.humidity?.toFixed(1) || '--'}
            unit="%"
            icon={<WaterDrop />}
            trend={{ value: 3, direction: 'up' }}
            color="#00bcd4"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Crop Health"
            value="Good"
            icon={<Grass />}
            color="#4caf50"
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        {/* Sensor Readings Chart */}
        <Grid item xs={12} lg={8}>
          <Card>
            <CardHeader title="Sensor Trends (24h)" />
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={demoChartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="time" />
                  <YAxis />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="moisture"
                    stackId="1"
                    stroke="#2196f3"
                    fill="#2196f3"
                    fillOpacity={0.3}
                    name="Moisture %"
                  />
                  <Area
                    type="monotone"
                    dataKey="temperature"
                    stackId="2"
                    stroke="#f44336"
                    fill="#f44336"
                    fillOpacity={0.3}
                    name="Temperature °C"
                  />
                  <Area
                    type="monotone"
                    dataKey="humidity"
                    stackId="3"
                    stroke="#00bcd4"
                    fill="#00bcd4"
                    fillOpacity={0.3}
                    name="Humidity %"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Current Readings */}
        <Grid item xs={12} lg={4}>
          <SensorCard
            readings={demoReadings}
            lastUpdated={
              currentReadings?.timestamp
                ? new Date(currentReadings.timestamp).toLocaleTimeString()
                : 'Just now'
            }
          />
        </Grid>

        {/* Irrigation Control */}
        <Grid item xs={12} lg={6}>
          <IrrigationControl
            zones={demoZones}
            onStart={handleStartIrrigation}
            onStop={handleStopIrrigation}
            onToggleMode={handleToggleMode}
          />
        </Grid>

        {/* Quick Actions & Alerts */}
        <Grid item xs={12} lg={6}>
          <Card>
            <CardHeader title="Recent Alerts" />
            <CardContent>
              <Box display="flex" flexDirection="column" gap={2}>
                <Alert severity="warning">
                  Soil moisture in Zone 2 dropping below threshold (35%)
                </Alert>
                <Alert severity="info">
                  Automatic irrigation scheduled for Zone 1 at 6:00 AM
                </Alert>
                <Alert severity="success">
                  All sensors operating normally
                </Alert>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;
