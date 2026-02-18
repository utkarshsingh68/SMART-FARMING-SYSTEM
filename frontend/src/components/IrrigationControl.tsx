import React from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  Typography,
  Box,
  Switch,
  Button,
  Chip,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  Opacity,
  Timer,
  PlayArrow,
  Stop,
  Settings,
} from '@mui/icons-material';

interface IrrigationZone {
  zone: number;
  isActive: boolean;
  startTime?: string;
  durationMinutes?: number;
  mode: 'manual' | 'automatic';
}

interface IrrigationControlProps {
  zones: IrrigationZone[];
  onStart: (zone: number, duration: number) => void;
  onStop: (zone: number) => void;
  onToggleMode: (zone: number) => void;
}

const IrrigationControl: React.FC<IrrigationControlProps> = ({
  zones,
  onStart,
  onStop,
  onToggleMode,
}) => {
  const formatDuration = (minutes: number) => {
    if (minutes < 60) return `${minutes} min`;
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    return `${hours}h ${mins}m`;
  };

  return (
    <Card>
      <CardHeader
        title="Irrigation Control"
        action={
          <Tooltip title="Irrigation Settings">
            <IconButton>
              <Settings />
            </IconButton>
          </Tooltip>
        }
      />
      <CardContent>
        <Box display="flex" flexDirection="column" gap={2}>
          {zones.length === 0 ? (
            <Typography color="text.secondary" textAlign="center" py={2}>
              No irrigation zones configured
            </Typography>
          ) : (
            zones.map((zone, index) => (
              <Box
                key={zone.zone ?? index}
                sx={{
                  p: 2,
                  borderRadius: 2,
                  bgcolor: zone.isActive ? 'primary.light' : 'grey.100',
                  color: zone.isActive ? 'primary.contrastText' : 'text.primary',
                  transition: 'all 0.3s ease',
                }}
              >
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Box display="flex" alignItems="center" gap={1}>
                    <Opacity />
                    <Typography variant="subtitle1" fontWeight="medium">
                      Zone {zone.zone}
                    </Typography>
                    {zone.isActive && (
                      <Chip
                        label="Active"
                        size="small"
                        color="success"
                        sx={{ ml: 1 }}
                      />
                    )}
                  </Box>
                  <Box display="flex" alignItems="center" gap={1}>
                    <Typography variant="caption">
                      {zone.mode === 'automatic' ? 'Auto' : 'Manual'}
                    </Typography>
                    <Switch
                      size="small"
                      checked={zone.mode === 'automatic'}
                      onChange={() => onToggleMode(zone.zone)}
                    />
                  </Box>
                </Box>

                {zone.isActive && zone.durationMinutes && (
                  <Box display="flex" alignItems="center" gap={1} mt={1}>
                    <Timer sx={{ fontSize: 16 }} />
                    <Typography variant="body2">
                      Running for {formatDuration(zone.durationMinutes)}
                    </Typography>
                  </Box>
                )}

                <Box display="flex" gap={1} mt={2}>
                  {zone.isActive ? (
                    <Button
                      variant="contained"
                      color="error"
                      size="small"
                      startIcon={<Stop />}
                      onClick={() => onStop(zone.zone)}
                      fullWidth
                    >
                      Stop
                    </Button>
                  ) : (
                    <>
                      <Button
                        variant="contained"
                        color="primary"
                        size="small"
                        startIcon={<PlayArrow />}
                        onClick={() => onStart(zone.zone, 15)}
                        sx={{ flex: 1 }}
                      >
                        15 min
                      </Button>
                      <Button
                        variant="contained"
                        color="primary"
                        size="small"
                        startIcon={<PlayArrow />}
                        onClick={() => onStart(zone.zone, 30)}
                        sx={{ flex: 1 }}
                      >
                        30 min
                      </Button>
                    </>
                  )}
                </Box>
              </Box>
            ))
          )}
        </Box>
      </CardContent>
    </Card>
  );
};

export default IrrigationControl;
