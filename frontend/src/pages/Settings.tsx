import React, { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import {
  Box,
  Card,
  CardContent,
  CardHeader,
  Typography,
  TextField,
  Button,
  Switch,
  FormControlLabel,
  Divider,
  Grid,
  Alert,
  Slider,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
} from '@mui/material';
import { Save, Refresh } from '@mui/icons-material';
import { RootState } from '../store';

const Settings: React.FC = () => {
  const { user } = useSelector((state: RootState) => state.auth);
  const [saved, setSaved] = useState(false);

  const [settings, setSettings] = useState({
    // User settings
    fullName: user?.full_name || '',
    email: user?.email || '',
    
    // Notification settings
    emailNotifications: true,
    pushNotifications: true,
    alertThreshold: 'medium',
    
    // Sensor settings
    sensorReadInterval: 60,
    dataRetentionDays: 30,
    
    // Irrigation settings
    autoIrrigationEnabled: true,
    moistureThresholdLow: 30,
    moistureThresholdHigh: 70,
    maxIrrigationMinutes: 60,
    
    // System settings
    timezone: 'Asia/Kolkata',
    temperatureUnit: 'C',
    language: 'en',
  });

  const handleChange = (key: string, value: any) => {
    setSettings({ ...settings, [key]: value });
  };

  const handleSave = () => {
    // Save settings to backend
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <Box className="fade-in">
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5" fontWeight="bold">
          Settings
        </Typography>
        <Button variant="contained" startIcon={<Save />} onClick={handleSave}>
          Save Changes
        </Button>
      </Box>

      {saved && (
        <Alert severity="success" sx={{ mb: 3 }}>
          Settings saved successfully!
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Account Settings */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardHeader title="Account Settings" />
            <CardContent>
              <Box display="flex" flexDirection="column" gap={2}>
                <TextField
                  label="Full Name"
                  value={settings.fullName}
                  onChange={(e) => handleChange('fullName', e.target.value)}
                  fullWidth
                />
                <TextField
                  label="Email"
                  value={settings.email}
                  onChange={(e) => handleChange('email', e.target.value)}
                  fullWidth
                  disabled
                />
                <Button variant="outlined">Change Password</Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Notification Settings */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardHeader title="Notifications" />
            <CardContent>
              <Box display="flex" flexDirection="column" gap={2}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.emailNotifications}
                      onChange={(e) => handleChange('emailNotifications', e.target.checked)}
                    />
                  }
                  label="Email Notifications"
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.pushNotifications}
                      onChange={(e) => handleChange('pushNotifications', e.target.checked)}
                    />
                  }
                  label="Push Notifications"
                />
                <FormControl fullWidth>
                  <InputLabel>Alert Sensitivity</InputLabel>
                  <Select
                    value={settings.alertThreshold}
                    label="Alert Sensitivity"
                    onChange={(e) => handleChange('alertThreshold', e.target.value)}
                  >
                    <MenuItem value="low">Low - Critical alerts only</MenuItem>
                    <MenuItem value="medium">Medium - Important alerts</MenuItem>
                    <MenuItem value="high">High - All alerts</MenuItem>
                  </Select>
                </FormControl>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Sensor Settings */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardHeader title="Sensor Configuration" />
            <CardContent>
              <Box display="flex" flexDirection="column" gap={3}>
                <Box>
                  <Typography gutterBottom>
                    Sensor Read Interval: {settings.sensorReadInterval} seconds
                  </Typography>
                  <Slider
                    value={settings.sensorReadInterval}
                    onChange={(_, v) => handleChange('sensorReadInterval', v)}
                    min={30}
                    max={300}
                    step={30}
                    marks={[
                      { value: 30, label: '30s' },
                      { value: 60, label: '1m' },
                      { value: 180, label: '3m' },
                      { value: 300, label: '5m' },
                    ]}
                  />
                </Box>
                <Box>
                  <Typography gutterBottom>
                    Data Retention: {settings.dataRetentionDays} days
                  </Typography>
                  <Slider
                    value={settings.dataRetentionDays}
                    onChange={(_, v) => handleChange('dataRetentionDays', v)}
                    min={7}
                    max={365}
                    marks={[
                      { value: 7, label: '7d' },
                      { value: 30, label: '30d' },
                      { value: 90, label: '90d' },
                      { value: 365, label: '1y' },
                    ]}
                  />
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Irrigation Settings */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardHeader title="Irrigation Settings" />
            <CardContent>
              <Box display="flex" flexDirection="column" gap={3}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.autoIrrigationEnabled}
                      onChange={(e) => handleChange('autoIrrigationEnabled', e.target.checked)}
                    />
                  }
                  label="Enable Automatic Irrigation"
                />
                <Box>
                  <Typography gutterBottom>
                    Moisture Thresholds: {settings.moistureThresholdLow}% - {settings.moistureThresholdHigh}%
                  </Typography>
                  <Slider
                    value={[settings.moistureThresholdLow, settings.moistureThresholdHigh]}
                    onChange={(_, v) => {
                      const values = v as number[];
                      handleChange('moistureThresholdLow', values[0]);
                      handleChange('moistureThresholdHigh', values[1]);
                    }}
                    min={0}
                    max={100}
                    valueLabelDisplay="auto"
                  />
                </Box>
                <Box>
                  <Typography gutterBottom>
                    Max Irrigation Duration: {settings.maxIrrigationMinutes} minutes
                  </Typography>
                  <Slider
                    value={settings.maxIrrigationMinutes}
                    onChange={(_, v) => handleChange('maxIrrigationMinutes', v)}
                    min={15}
                    max={120}
                    step={15}
                  />
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* System Settings */}
        <Grid item xs={12}>
          <Card>
            <CardHeader title="System Settings" />
            <CardContent>
              <Grid container spacing={3}>
                <Grid item xs={12} sm={4}>
                  <FormControl fullWidth>
                    <InputLabel>Timezone</InputLabel>
                    <Select
                      value={settings.timezone}
                      label="Timezone"
                      onChange={(e) => handleChange('timezone', e.target.value)}
                    >
                      <MenuItem value="Asia/Kolkata">Asia/Kolkata (IST)</MenuItem>
                      <MenuItem value="America/New_York">America/New_York (EST)</MenuItem>
                      <MenuItem value="Europe/London">Europe/London (GMT)</MenuItem>
                      <MenuItem value="Asia/Tokyo">Asia/Tokyo (JST)</MenuItem>
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} sm={4}>
                  <FormControl fullWidth>
                    <InputLabel>Temperature Unit</InputLabel>
                    <Select
                      value={settings.temperatureUnit}
                      label="Temperature Unit"
                      onChange={(e) => handleChange('temperatureUnit', e.target.value)}
                    >
                      <MenuItem value="C">Celsius (°C)</MenuItem>
                      <MenuItem value="F">Fahrenheit (°F)</MenuItem>
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} sm={4}>
                  <FormControl fullWidth>
                    <InputLabel>Language</InputLabel>
                    <Select
                      value={settings.language}
                      label="Language"
                      onChange={(e) => handleChange('language', e.target.value)}
                    >
                      <MenuItem value="en">English</MenuItem>
                      <MenuItem value="hi">Hindi</MenuItem>
                      <MenuItem value="es">Spanish</MenuItem>
                    </Select>
                  </FormControl>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Settings;
