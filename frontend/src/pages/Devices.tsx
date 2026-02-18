import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Card,
  CardContent,
  CardHeader,
  Typography,
  Button,
  Chip,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
} from '@mui/material';
import {
  Add,
  Refresh,
  Delete,
  Edit,
  Sensors,
  Router,
  Memory,
  SignalCellularAlt,
  BatteryChargingFull,
} from '@mui/icons-material';
import { RootState } from '../store';
import { fetchDevices } from '../store/deviceSlice';

const Devices: React.FC = () => {
  const dispatch = useDispatch();
  const { devices, loading } = useSelector((state: RootState) => state.devices);
  const [dialogOpen, setDialogOpen] = React.useState(false);

  useEffect(() => {
    dispatch(fetchDevices() as any);
  }, [dispatch]);

  // Demo devices
  const defaultDevices: any[] = [
    {
      id: '1',
      device_id: 'ESP32_A1B2C3D4',
      name: 'Field Sensor Node 1',
      type: 'sensor_node',
      status: 'online',
      firmware_version: '1.0.0',
      last_seen: new Date().toISOString(),
      battery_level: 85,
      wifi_rssi: -45,
    },
    {
      id: '2',
      device_id: 'ESP32_E5F6G7H8',
      name: 'Irrigation Controller',
      type: 'irrigation',
      status: 'online',
      firmware_version: '1.0.0',
      last_seen: new Date(Date.now() - 60000).toISOString(),
      wifi_rssi: -52,
    },
    {
      id: '3',
      device_id: 'ESP32_I9J0K1L2',
      name: 'Weather Station',
      type: 'weather',
      status: 'offline',
      firmware_version: '0.9.5',
      last_seen: new Date(Date.now() - 3600000).toISOString(),
      battery_level: 12,
      wifi_rssi: -78,
    },
    {
      id: '4',
      device_id: 'ESP32_M3N4O5P6',
      name: 'Field Sensor Node 2',
      type: 'sensor_node',
      status: 'online',
      firmware_version: '1.0.0',
      last_seen: new Date(Date.now() - 120000).toISOString(),
      battery_level: 92,
      wifi_rssi: -38,
    },
  ];
  
  const demoDevices: any[] = devices.length > 0 ? devices : defaultDevices;

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online':
        return 'success';
      case 'offline':
        return 'error';
      default:
        return 'warning';
    }
  };

  const getDeviceIcon = (type: string) => {
    switch (type) {
      case 'sensor_node':
        return <Sensors />;
      case 'irrigation':
        return <Router />;
      case 'weather':
        return <Memory />;
      default:
        return <Sensors />;
    }
  };

  const getSignalStrength = (rssi: number) => {
    if (rssi > -50) return { label: 'Excellent', color: 'success' };
    if (rssi > -60) return { label: 'Good', color: 'success' };
    if (rssi > -70) return { label: 'Fair', color: 'warning' };
    return { label: 'Weak', color: 'error' };
  };

  return (
    <Box className="fade-in">
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5" fontWeight="bold">
          Device Management
        </Typography>
        <Box display="flex" gap={1}>
          <Button variant="outlined" startIcon={<Refresh />} onClick={() => dispatch(fetchDevices() as any)}>
            Refresh
          </Button>
          <Button variant="contained" startIcon={<Add />} onClick={() => setDialogOpen(true)}>
            Add Device
          </Button>
        </Box>
      </Box>

      {/* Summary Cards */}
      <Grid container spacing={3} mb={3}>
        <Grid item xs={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="caption" color="text.secondary">
                Total Devices
              </Typography>
              <Typography variant="h4" fontWeight="bold">
                {demoDevices.length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="caption" color="text.secondary">
                Online
              </Typography>
              <Typography variant="h4" fontWeight="bold" color="success.main">
                {demoDevices.filter((d: any) => d.status === 'online').length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="caption" color="text.secondary">
                Offline
              </Typography>
              <Typography variant="h4" fontWeight="bold" color="error.main">
                {demoDevices.filter((d: any) => d.status === 'offline').length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="caption" color="text.secondary">
                Low Battery
              </Typography>
              <Typography variant="h4" fontWeight="bold" color="warning.main">
                {demoDevices.filter((d: any) => d.battery_level && d.battery_level < 20).length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Devices Table */}
      <Card>
        <CardHeader title="Registered Devices" />
        <CardContent>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Device</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Signal</TableCell>
                  <TableCell>Battery</TableCell>
                  <TableCell>Firmware</TableCell>
                  <TableCell>Last Seen</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {demoDevices.map((device: any) => (
                  <TableRow key={device.id}>
                    <TableCell>
                      <Box display="flex" alignItems="center" gap={1}>
                        {getDeviceIcon(device.type)}
                        <Box>
                          <Typography variant="body2" fontWeight="medium">
                            {device.name}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {device.device_id}
                          </Typography>
                        </Box>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Chip label={device.type.replace('_', ' ')} size="small" variant="outlined" />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={device.status}
                        size="small"
                        color={getStatusColor(device.status) as any}
                      />
                    </TableCell>
                    <TableCell>
                      {device.wifi_rssi && (
                        <Box display="flex" alignItems="center" gap={0.5}>
                          <SignalCellularAlt fontSize="small" />
                          <Typography variant="caption">
                            {getSignalStrength(device.wifi_rssi).label}
                          </Typography>
                        </Box>
                      )}
                    </TableCell>
                    <TableCell>
                      {device.battery_level !== undefined && (
                        <Box display="flex" alignItems="center" gap={0.5}>
                          <BatteryChargingFull
                            fontSize="small"
                            color={device.battery_level < 20 ? 'error' : 'success'}
                          />
                          <Typography variant="caption">{device.battery_level}%</Typography>
                        </Box>
                      )}
                    </TableCell>
                    <TableCell>v{device.firmware_version}</TableCell>
                    <TableCell>
                      <Typography variant="caption">
                        {new Date(device.last_seen).toLocaleString()}
                      </Typography>
                    </TableCell>
                    <TableCell align="right">
                      <IconButton size="small">
                        <Edit fontSize="small" />
                      </IconButton>
                      <IconButton size="small" color="error">
                        <Delete fontSize="small" />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>

      {/* Add Device Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Register New Device</DialogTitle>
        <DialogContent>
          <Box display="flex" flexDirection="column" gap={2} mt={1}>
            <TextField label="Device ID" placeholder="ESP32_XXXXXXXX" fullWidth />
            <TextField label="Device Name" placeholder="Field Sensor Node" fullWidth />
            <FormControl fullWidth>
              <InputLabel>Device Type</InputLabel>
              <Select label="Device Type" defaultValue="sensor_node">
                <MenuItem value="sensor_node">Sensor Node</MenuItem>
                <MenuItem value="irrigation">Irrigation Controller</MenuItem>
                <MenuItem value="weather">Weather Station</MenuItem>
              </Select>
            </FormControl>
            <TextField label="Location" placeholder="North Field, Zone A" fullWidth />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => setDialogOpen(false)}>
            Register
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Devices;
