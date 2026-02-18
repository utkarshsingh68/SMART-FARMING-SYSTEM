import React, { useState } from 'react';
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
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
} from '@mui/material';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

const Analytics: React.FC = () => {
  const [timeRange, setTimeRange] = useState('7d');
  const [metric, setMetric] = useState('moisture');

  // Demo data
  const dailyUsage = [
    { day: 'Mon', water: 450, energy: 12 },
    { day: 'Tue', water: 380, energy: 10 },
    { day: 'Wed', water: 520, energy: 15 },
    { day: 'Thu', water: 410, energy: 11 },
    { day: 'Fri', water: 390, energy: 10 },
    { day: 'Sat', water: 280, energy: 7 },
    { day: 'Sun', water: 320, energy: 8 },
  ];

  const zoneDistribution = [
    { name: 'Zone 1', value: 35, color: '#2196f3' },
    { name: 'Zone 2', value: 28, color: '#4caf50' },
    { name: 'Zone 3', value: 22, color: '#ff9800' },
    { name: 'Zone 4', value: 15, color: '#9c27b0' },
  ];

  const monthlyTrends = [
    { month: 'Jan', moisture: 45, temp: 18, yield: 82 },
    { month: 'Feb', moisture: 48, temp: 22, yield: 85 },
    { month: 'Mar', moisture: 42, temp: 26, yield: 88 },
    { month: 'Apr', moisture: 38, temp: 30, yield: 86 },
    { month: 'May', moisture: 35, temp: 34, yield: 84 },
    { month: 'Jun', moisture: 40, temp: 32, yield: 90 },
  ];

  const alerts = [
    { id: 1, type: 'warning', message: 'Low soil moisture detected in Zone 2', time: '2 hours ago' },
    { id: 2, type: 'info', message: 'Scheduled irrigation completed for Zone 1', time: '4 hours ago' },
    { id: 3, type: 'success', message: 'All sensors reporting normal readings', time: '6 hours ago' },
    { id: 4, type: 'warning', message: 'High temperature alert (34°C)', time: '8 hours ago' },
  ];

  return (
    <Box className="fade-in">
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5" fontWeight="bold">
          Analytics & Reports
        </Typography>
        <Box display="flex" gap={2}>
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>Metric</InputLabel>
            <Select value={metric} label="Metric" onChange={(e) => setMetric(e.target.value)}>
              <MenuItem value="moisture">Moisture</MenuItem>
              <MenuItem value="temperature">Temperature</MenuItem>
              <MenuItem value="irrigation">Irrigation</MenuItem>
            </Select>
          </FormControl>
          <ToggleButtonGroup
            value={timeRange}
            exclusive
            onChange={(_, v) => v && setTimeRange(v)}
            size="small"
          >
            <ToggleButton value="7d">7D</ToggleButton>
            <ToggleButton value="30d">30D</ToggleButton>
            <ToggleButton value="90d">90D</ToggleButton>
          </ToggleButtonGroup>
        </Box>
      </Box>

      {/* Summary Stats */}
      <Grid container spacing={3} mb={3}>
        {[
          { label: 'Water Used', value: '2,750L', change: '+12%', color: '#2196f3' },
          { label: 'Energy Saved', value: '18%', change: '+5%', color: '#4caf50' },
          { label: 'Avg. Soil Health', value: '87%', change: '+3%', color: '#ff9800' },
          { label: 'Yield Prediction', value: '+15%', change: 'vs last year', color: '#9c27b0' },
        ].map((stat) => (
          <Grid item xs={6} md={3} key={stat.label}>
            <Card>
              <CardContent>
                <Typography variant="caption" color="text.secondary">
                  {stat.label}
                </Typography>
                <Typography variant="h4" fontWeight="bold" sx={{ color: stat.color }}>
                  {stat.value}
                </Typography>
                <Typography variant="body2" color="success.main">
                  {stat.change}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={3}>
        {/* Water Usage Chart */}
        <Grid item xs={12} md={8}>
          <Card>
            <CardHeader title="Water & Energy Usage (This Week)" />
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={dailyUsage}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="day" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Bar yAxisId="left" dataKey="water" name="Water (L)" fill="#2196f3" radius={[4, 4, 0, 0]} />
                  <Bar yAxisId="right" dataKey="energy" name="Energy (kWh)" fill="#ff9800" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Zone Distribution */}
        <Grid item xs={12} md={4}>
          <Card>
            <CardHeader title="Irrigation by Zone" />
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={zoneDistribution}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    dataKey="value"
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  >
                    {zoneDistribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Monthly Trends */}
        <Grid item xs={12}>
          <Card>
            <CardHeader title="Monthly Trends" />
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={monthlyTrends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="moisture" name="Avg Moisture %" stroke="#2196f3" strokeWidth={2} />
                  <Line type="monotone" dataKey="temp" name="Avg Temp °C" stroke="#f44336" strokeWidth={2} />
                  <Line type="monotone" dataKey="yield" name="Yield Index" stroke="#4caf50" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* Recent Alerts */}
        <Grid item xs={12}>
          <Card>
            <CardHeader title="Recent Alerts & Events" />
            <CardContent>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Type</TableCell>
                      <TableCell>Message</TableCell>
                      <TableCell>Time</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {alerts.map((alert) => (
                      <TableRow key={alert.id}>
                        <TableCell>
                          <Chip
                            label={alert.type}
                            size="small"
                            color={
                              alert.type === 'warning'
                                ? 'warning'
                                : alert.type === 'success'
                                ? 'success'
                                : 'info'
                            }
                          />
                        </TableCell>
                        <TableCell>{alert.message}</TableCell>
                        <TableCell>{alert.time}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Analytics;
