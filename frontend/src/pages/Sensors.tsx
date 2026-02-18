import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Card,
  CardContent,
  CardHeader,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  ToggleButtonGroup,
  ToggleButton,
  Chip,
} from '@mui/material';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { RootState } from '../store';
import { fetchHistoricalData } from '../store/sensorSlice';

const Sensors: React.FC = () => {
  const dispatch = useDispatch();
  const { historicalData, loading } = useSelector((state: RootState) => state.sensors);
  
  const [selectedSensor, setSelectedSensor] = useState('all');
  const [timeRange, setTimeRange] = useState('24h');

  useEffect(() => {
    const hours = timeRange === '1h' ? 1 : timeRange === '6h' ? 6 : timeRange === '24h' ? 24 : 168;
    dispatch(fetchHistoricalData({ hours }) as any);
  }, [dispatch, timeRange]);

  // Demo data
  const demoData = Array.from({ length: 24 }, (_, i) => ({
    time: `${String(i).padStart(2, '0')}:00`,
    soil_moisture: 40 + Math.random() * 20,
    temperature: 22 + Math.random() * 12,
    humidity: 50 + Math.random() * 25,
    ph: 6.2 + Math.random() * 1.2,
    nitrogen: 35 + Math.random() * 20,
    phosphorus: 25 + Math.random() * 15,
    potassium: 30 + Math.random() * 20,
  }));

  const chartData = historicalData.length > 0
    ? historicalData.map((r: any) => ({
        time: new Date(r.timestamp).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        ...r,
      }))
    : demoData;

  const sensors = [
    { key: 'soil_moisture', name: 'Soil Moisture', color: '#2196f3', unit: '%' },
    { key: 'temperature', name: 'Temperature', color: '#f44336', unit: '°C' },
    { key: 'humidity', name: 'Humidity', color: '#00bcd4', unit: '%' },
    { key: 'ph', name: 'pH Level', color: '#9c27b0', unit: '' },
    { key: 'nitrogen', name: 'Nitrogen', color: '#4caf50', unit: 'mg/kg' },
    { key: 'phosphorus', name: 'Phosphorus', color: '#ff9800', unit: 'mg/kg' },
    { key: 'potassium', name: 'Potassium', color: '#e91e63', unit: 'mg/kg' },
  ];

  const getLatestValue = (key: string) => {
    const latest = chartData[chartData.length - 1];
    return latest ? latest[key]?.toFixed(1) : '--';
  };

  return (
    <Box className="fade-in">
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5" fontWeight="bold">
          Sensor Monitoring
        </Typography>
        <Box display="flex" gap={2}>
          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>Sensor</InputLabel>
            <Select
              value={selectedSensor}
              label="Sensor"
              onChange={(e) => setSelectedSensor(e.target.value)}
            >
              <MenuItem value="all">All Sensors</MenuItem>
              {sensors.map((s) => (
                <MenuItem key={s.key} value={s.key}>
                  {s.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <ToggleButtonGroup
            value={timeRange}
            exclusive
            onChange={(_, value) => value && setTimeRange(value)}
            size="small"
          >
            <ToggleButton value="1h">1H</ToggleButton>
            <ToggleButton value="6h">6H</ToggleButton>
            <ToggleButton value="24h">24H</ToggleButton>
            <ToggleButton value="7d">7D</ToggleButton>
          </ToggleButtonGroup>
        </Box>
      </Box>

      {/* Current Values Grid */}
      <Grid container spacing={2} mb={3}>
        {sensors.map((sensor) => (
          <Grid item xs={6} sm={4} md={3} lg={12 / 7} key={sensor.key}>
            <Card>
              <CardContent sx={{ py: 2, px: 2 }}>
                <Typography variant="caption" color="text.secondary">
                  {sensor.name}
                </Typography>
                <Box display="flex" alignItems="baseline" gap={0.5}>
                  <Typography variant="h5" fontWeight="bold" sx={{ color: sensor.color }}>
                    {getLatestValue(sensor.key)}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {sensor.unit}
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Main Chart */}
      <Card>
        <CardHeader
          title="Sensor Trends"
          action={
            <Box display="flex" gap={1}>
              {sensors
                .filter((s) => selectedSensor === 'all' || selectedSensor === s.key)
                .map((s) => (
                  <Chip
                    key={s.key}
                    label={s.name}
                    size="small"
                    sx={{ bgcolor: `${s.color}20`, color: s.color }}
                  />
                ))}
            </Box>
          }
        />
        <CardContent>
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Legend />
              {sensors
                .filter((s) => selectedSensor === 'all' || selectedSensor === s.key)
                .map((sensor) => (
                  <Line
                    key={sensor.key}
                    type="monotone"
                    dataKey={sensor.key}
                    name={sensor.name}
                    stroke={sensor.color}
                    strokeWidth={2}
                    dot={false}
                  />
                ))}
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Individual Sensor Cards */}
      <Grid container spacing={3} mt={2}>
        {sensors.slice(0, 4).map((sensor) => (
          <Grid item xs={12} md={6} key={sensor.key}>
            <Card>
              <CardHeader
                title={sensor.name}
                action={
                  <Typography variant="h5" fontWeight="bold" sx={{ color: sensor.color }}>
                    {getLatestValue(sensor.key)} {sensor.unit}
                  </Typography>
                }
              />
              <CardContent>
                <ResponsiveContainer width="100%" height={150}>
                  <LineChart data={chartData}>
                    <XAxis dataKey="time" hide />
                    <YAxis hide domain={['auto', 'auto']} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey={sensor.key}
                      stroke={sensor.color}
                      strokeWidth={2}
                      dot={false}
                      fill={`${sensor.color}20`}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
    </Box>
  );
};

export default Sensors;
