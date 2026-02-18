import React from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  Typography,
  Box,
  LinearProgress,
  Chip,
} from '@mui/material';
import {
  Opacity,
  Thermostat,
  WaterDrop,
  Science,
  WbSunny,
} from '@mui/icons-material';

interface SensorReading {
  soilMoisture: number;
  temperature: number;
  humidity: number;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  ph: number;
  lightIntensity: number;
}

interface SensorCardProps {
  readings: SensorReading;
  lastUpdated?: string;
}

const SensorCard: React.FC<SensorCardProps> = ({ readings, lastUpdated }) => {
  const getStatusColor = (value: number, min: number, max: number) => {
    if (value < min) return 'warning';
    if (value > max) return 'error';
    return 'success';
  };

  const getProgressColor = (value: number, min: number, max: number): 'success' | 'warning' | 'error' => {
    if (value < min) return 'warning';
    if (value > max) return 'error';
    return 'success';
  };

  const sensors = [
    {
      name: 'Soil Moisture',
      value: readings.soilMoisture,
      unit: '%',
      icon: <Opacity />,
      min: 30,
      max: 70,
      color: '#2196f3',
    },
    {
      name: 'Temperature',
      value: readings.temperature,
      unit: '°C',
      icon: <Thermostat />,
      min: 15,
      max: 35,
      color: '#f44336',
    },
    {
      name: 'Humidity',
      value: readings.humidity,
      unit: '%',
      icon: <WaterDrop />,
      min: 40,
      max: 80,
      color: '#00bcd4',
    },
    {
      name: 'pH Level',
      value: readings.ph,
      unit: '',
      icon: <Science />,
      min: 6.0,
      max: 7.5,
      color: '#9c27b0',
    },
    {
      name: 'Light',
      value: readings.lightIntensity,
      unit: 'lux',
      icon: <WbSunny />,
      min: 10000,
      max: 50000,
      color: '#ff9800',
    },
  ];

  return (
    <Card>
      <CardHeader
        title="Sensor Readings"
        subheader={lastUpdated ? `Last updated: ${lastUpdated}` : undefined}
        action={
          <Chip
            label="Live"
            size="small"
            color="success"
            sx={{ animation: 'pulse 2s infinite' }}
          />
        }
      />
      <CardContent>
        <Box display="flex" flexDirection="column" gap={2}>
          {sensors.map((sensor) => (
            <Box key={sensor.name}>
              <Box display="flex" justifyContent="space-between" alignItems="center" mb={0.5}>
                <Box display="flex" alignItems="center" gap={1}>
                  <Box sx={{ color: sensor.color }}>{sensor.icon}</Box>
                  <Typography variant="body2">{sensor.name}</Typography>
                </Box>
                <Typography variant="body1" fontWeight="medium">
                  {sensor.value.toFixed(1)} {sensor.unit}
                </Typography>
              </Box>
              <LinearProgress
                variant="determinate"
                value={Math.min(
                  ((sensor.value - sensor.min) / (sensor.max - sensor.min)) * 100,
                  100
                )}
                color={getProgressColor(sensor.value, sensor.min, sensor.max)}
                sx={{ height: 6, borderRadius: 3 }}
              />
            </Box>
          ))}
        </Box>

        <Box mt={3}>
          <Typography variant="subtitle2" gutterBottom>
            NPK Levels (mg/kg)
          </Typography>
          <Box display="flex" gap={2} mt={1}>
            <Chip
              label={`N: ${readings.nitrogen}`}
              size="small"
              sx={{ bgcolor: '#4caf50', color: 'white' }}
            />
            <Chip
              label={`P: ${readings.phosphorus}`}
              size="small"
              sx={{ bgcolor: '#ff9800', color: 'white' }}
            />
            <Chip
              label={`K: ${readings.potassium}`}
              size="small"
              sx={{ bgcolor: '#9c27b0', color: 'white' }}
            />
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
};

export default SensorCard;
