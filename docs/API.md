# API Reference

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication

All endpoints (except `/auth/token` and `/auth/register`) require a Bearer token.

### Login
```http
POST /auth/token
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=yourpassword
```

**Response:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

### Register
```http
POST /auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword",
  "full_name": "John Doe"
}
```

### Get Current User
```http
GET /auth/me
Authorization: Bearer <access_token>
```

---

## Sensors API

### Get Current Readings
```http
GET /sensors/current?device_id=ESP32_001
Authorization: Bearer <token>
```

**Response:**
```json
{
  "device_id": "ESP32_001",
  "soil_moisture": 45.2,
  "temperature": 28.5,
  "humidity": 65.0,
  "nitrogen": 45,
  "phosphorus": 32,
  "potassium": 38,
  "ph": 6.8,
  "light_intensity": 25000,
  "rainfall": 0,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Get Historical Data
```http
GET /sensors/history?device_id=ESP32_001&hours=24&limit=100
Authorization: Bearer <token>
```

### Get Sensor Statistics
```http
GET /sensors/stats?device_id=ESP32_001&hours=24
Authorization: Bearer <token>
```

**Response:**
```json
{
  "soil_moisture": {
    "min": 35.0,
    "max": 65.0,
    "avg": 48.5,
    "current": 45.2
  },
  "temperature": {
    "min": 22.0,
    "max": 34.0,
    "avg": 28.0,
    "current": 28.5
  }
}
```

---

## Irrigation API

### Get Status
```http
GET /irrigation/status
Authorization: Bearer <token>
```

**Response:**
```json
{
  "zones": [
    {
      "zone": 1,
      "is_active": false,
      "mode": "automatic"
    },
    {
      "zone": 2,
      "is_active": true,
      "start_time": "2024-01-15T10:00:00Z",
      "duration_minutes": 30,
      "mode": "manual"
    }
  ]
}
```

### Control Irrigation
```http
POST /irrigation/control
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "start",
  "zone": 1,
  "duration_minutes": 30
}
```

### Get Irrigation Logs
```http
GET /irrigation/logs?limit=50
Authorization: Bearer <token>
```

---

## Predictions API

### Irrigation Prediction
```http
POST /predictions/irrigation
Authorization: Bearer <token>
Content-Type: application/json

{
  "soil_moisture": 35,
  "temperature": 28,
  "humidity": 65,
  "rainfall": 0
}
```

**Response:**
```json
{
  "prediction": "irrigate",
  "confidence": 0.85,
  "model_used": "random_forest",
  "recommendations": [
    "Soil moisture is below optimal threshold",
    "Recommended irrigation duration: 25-30 minutes"
  ]
}
```

### Crop Recommendation
```http
POST /predictions/crop
Authorization: Bearer <token>
Content-Type: application/json

{
  "nitrogen": 45,
  "phosphorus": 32,
  "potassium": 38,
  "temperature": 28,
  "humidity": 65,
  "ph": 6.8,
  "rainfall": 200
}
```

### Fertilizer Recommendation
```http
POST /predictions/fertilizer
Authorization: Bearer <token>
Content-Type: application/json

{
  "nitrogen": 45,
  "phosphorus": 32,
  "potassium": 38,
  "soil_type": "loamy",
  "crop_type": "rice"
}
```

### Soil Health Analysis
```http
POST /predictions/soil-health
Authorization: Bearer <token>
Content-Type: application/json

{
  "nitrogen": 45,
  "phosphorus": 32,
  "potassium": 38,
  "ph": 6.8,
  "organic_matter": 3.5
}
```

---

## Chatbot API

### Send Message
```http
POST /chatbot/message
Authorization: Bearer <token>
Content-Type: application/json

{
  "message": "What crops should I plant based on current soil conditions?",
  "session_id": "optional-session-id"
}
```

**Response:**
```json
{
  "response": "Based on your current soil conditions...",
  "session_id": "abc123",
  "suggestions": [
    "Tell me more about rice cultivation",
    "What fertilizers do you recommend?"
  ]
}
```

### Get Chat History
```http
GET /chatbot/history/{session_id}?limit=50
Authorization: Bearer <token>
```

---

## Devices API

### List Devices
```http
GET /devices
Authorization: Bearer <token>
```

### Register Device
```http
POST /devices/register
Authorization: Bearer <token>
Content-Type: application/json

{
  "device_id": "ESP32_NEW001",
  "name": "Field Sensor Node 5",
  "type": "sensor_node"
}
```

### Update Device
```http
PUT /devices/{device_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Updated Name",
  "location": "North Field"
}
```

### Send Command
```http
POST /devices/{device_id}/command
Authorization: Bearer <token>
Content-Type: application/json

{
  "command": "restart"
}
```

---

## Analytics API

### Dashboard Stats
```http
GET /analytics/dashboard
Authorization: Bearer <token>
```

### Get Trends
```http
GET /analytics/trends?metric=soil_moisture&period=7d
Authorization: Bearer <token>
```

### Get Alerts
```http
GET /analytics/alerts?limit=20
Authorization: Bearer <token>
```

---

## Error Responses

All errors follow this format:
```json
{
  "detail": "Error message here"
}
```

### Common Status Codes
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error

---

## Rate Limiting

API requests are rate-limited to:
- **Authentication endpoints**: 10 requests/minute
- **Regular endpoints**: 100 requests/minute
- **Prediction endpoints**: 30 requests/minute

Exceeded limits return `429 Too Many Requests`.

---

## WebSocket Endpoints

### Real-time Sensor Updates
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/sensors');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Sensor update:', data);
};
```

### Real-time Alerts
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/alerts');
ws.onmessage = (event) => {
  const alert = JSON.parse(event.data);
  console.log('New alert:', alert);
};
```
