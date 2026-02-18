import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Card,
  CardContent,
  CardHeader,
  Typography,
  Button,
  Switch,
  FormControlLabel,
  Slider,
  Chip,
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
  IconButton,
} from '@mui/material';
import {
  PlayArrow,
  Stop,
  Schedule,
  History,
  Add,
  Delete,
  Edit,
} from '@mui/icons-material';
import { RootState } from '../store';
import {
  fetchIrrigationStatus,
  startIrrigation,
  stopIrrigation,
  fetchIrrigationLogs,
} from '../store/irrigationSlice';

const Irrigation: React.FC = () => {
  const dispatch = useDispatch();
  const { zones, logs, loading } = useSelector((state: RootState) => state.irrigation);
  
  const [scheduleDialogOpen, setScheduleDialogOpen] = useState(false);
  const [manualDuration, setManualDuration] = useState(30);

  useEffect(() => {
    dispatch(fetchIrrigationStatus() as any);
    dispatch(fetchIrrigationLogs(20) as any);
  }, [dispatch]);

  // Demo zones
  const demoZones = zones.length > 0 ? zones : [
    { zone: 1, is_active: false, mode: 'automatic' },
    { zone: 2, is_active: true, start_time: new Date().toISOString(), duration_minutes: 25, mode: 'manual' },
    { zone: 3, is_active: false, mode: 'automatic' },
    { zone: 4, is_active: false, mode: 'automatic' },
  ];

  // Demo logs
  const demoLogs = logs.length > 0 ? logs : [
    { id: '1', zone: 2, action: 'start', timestamp: new Date().toISOString(), duration_minutes: 30, triggered_by: 'manual' },
    { id: '2', zone: 1, action: 'stop', timestamp: new Date(Date.now() - 3600000).toISOString(), duration_minutes: 25, triggered_by: 'automatic' },
    { id: '3', zone: 1, action: 'start', timestamp: new Date(Date.now() - 5100000).toISOString(), duration_minutes: 25, triggered_by: 'automatic' },
    { id: '4', zone: 3, action: 'stop', timestamp: new Date(Date.now() - 7200000).toISOString(), duration_minutes: 15, triggered_by: 'schedule' },
  ];

  const handleStart = (zone: number) => {
    dispatch(startIrrigation({ zone, duration_minutes: manualDuration }) as any);
  };

  const handleStop = (zone: number) => {
    dispatch(stopIrrigation(zone) as any);
  };

  return (
    <Box className="fade-in">
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5" fontWeight="bold">
          Irrigation Management
        </Typography>
        <Button
          variant="contained"
          startIcon={<Schedule />}
          onClick={() => setScheduleDialogOpen(true)}
        >
          New Schedule
        </Button>
      </Box>

      {/* Zone Controls */}
      <Grid container spacing={3} mb={3}>
        {demoZones.map((zone: any) => (
          <Grid item xs={12} sm={6} md={3} key={zone.zone}>
            <Card
              sx={{
                border: zone.is_active ? '2px solid' : 'none',
                borderColor: 'primary.main',
              }}
            >
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="start" mb={2}>
                  <Box>
                    <Typography variant="h6">Zone {zone.zone}</Typography>
                    <Chip
                      label={zone.is_active ? 'Active' : 'Inactive'}
                      size="small"
                      color={zone.is_active ? 'success' : 'default'}
                      sx={{ mt: 0.5 }}
                    />
                  </Box>
                  <FormControlLabel
                    control={<Switch checked={zone.mode === 'automatic'} size="small" />}
                    label={<Typography variant="caption">Auto</Typography>}
                    labelPlacement="top"
                  />
                </Box>

                {zone.is_active && (
                  <Box mb={2}>
                    <Typography variant="body2" color="text.secondary">
                      Running for {zone.duration_minutes || 0} min
                    </Typography>
                  </Box>
                )}

                <Box>
                  <Typography variant="caption" color="text.secondary" gutterBottom>
                    Duration (minutes)
                  </Typography>
                  <Slider
                    value={manualDuration}
                    onChange={(_, val) => setManualDuration(val as number)}
                    min={5}
                    max={120}
                    step={5}
                    marks={[
                      { value: 15, label: '15' },
                      { value: 60, label: '60' },
                      { value: 120, label: '120' },
                    ]}
                    disabled={zone.is_active}
                    size="small"
                  />
                </Box>

                <Box display="flex" gap={1} mt={2}>
                  {zone.is_active ? (
                    <Button
                      fullWidth
                      variant="contained"
                      color="error"
                      startIcon={<Stop />}
                      onClick={() => handleStop(zone.zone)}
                    >
                      Stop
                    </Button>
                  ) : (
                    <Button
                      fullWidth
                      variant="contained"
                      color="primary"
                      startIcon={<PlayArrow />}
                      onClick={() => handleStart(zone.zone)}
                    >
                      Start
                    </Button>
                  )}
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Schedules */}
      <Card sx={{ mb: 3 }}>
        <CardHeader
          title="Irrigation Schedules"
          action={
            <IconButton onClick={() => setScheduleDialogOpen(true)}>
              <Add />
            </IconButton>
          }
        />
        <CardContent>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Zone</TableCell>
                  <TableCell>Start Time</TableCell>
                  <TableCell>Duration</TableCell>
                  <TableCell>Days</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                <TableRow>
                  <TableCell>Zone 1</TableCell>
                  <TableCell>06:00 AM</TableCell>
                  <TableCell>30 min</TableCell>
                  <TableCell>Mon, Wed, Fri</TableCell>
                  <TableCell>
                    <Chip label="Active" size="small" color="success" />
                  </TableCell>
                  <TableCell align="right">
                    <IconButton size="small">
                      <Edit />
                    </IconButton>
                    <IconButton size="small" color="error">
                      <Delete />
                    </IconButton>
                  </TableCell>
                </TableRow>
                <TableRow>
                  <TableCell>Zone 2</TableCell>
                  <TableCell>07:00 PM</TableCell>
                  <TableCell>20 min</TableCell>
                  <TableCell>Daily</TableCell>
                  <TableCell>
                    <Chip label="Active" size="small" color="success" />
                  </TableCell>
                  <TableCell align="right">
                    <IconButton size="small">
                      <Edit />
                    </IconButton>
                    <IconButton size="small" color="error">
                      <Delete />
                    </IconButton>
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>

      {/* Activity Log */}
      <Card>
        <CardHeader title="Recent Activity" avatar={<History />} />
        <CardContent>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Time</TableCell>
                  <TableCell>Zone</TableCell>
                  <TableCell>Action</TableCell>
                  <TableCell>Duration</TableCell>
                  <TableCell>Triggered By</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {demoLogs.map((log: any) => (
                  <TableRow key={log.id}>
                    <TableCell>
                      {new Date(log.timestamp).toLocaleString()}
                    </TableCell>
                    <TableCell>Zone {log.zone}</TableCell>
                    <TableCell>
                      <Chip
                        label={log.action}
                        size="small"
                        color={log.action === 'start' ? 'primary' : 'default'}
                      />
                    </TableCell>
                    <TableCell>{log.duration_minutes} min</TableCell>
                    <TableCell>
                      <Chip label={log.triggered_by} size="small" variant="outlined" />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>

      {/* Schedule Dialog */}
      <Dialog open={scheduleDialogOpen} onClose={() => setScheduleDialogOpen(false)}>
        <DialogTitle>Create Irrigation Schedule</DialogTitle>
        <DialogContent>
          <Box display="flex" flexDirection="column" gap={2} mt={1} minWidth={300}>
            <TextField select label="Zone" defaultValue={1} fullWidth>
              {[1, 2, 3, 4].map((z) => (
                <option key={z} value={z}>
                  Zone {z}
                </option>
              ))}
            </TextField>
            <TextField label="Start Time" type="time" fullWidth InputLabelProps={{ shrink: true }} />
            <TextField label="Duration (minutes)" type="number" defaultValue={30} fullWidth />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setScheduleDialogOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => setScheduleDialogOpen(false)}>
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Irrigation;
