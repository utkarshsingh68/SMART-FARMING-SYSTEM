# 🌾 Smart Precision Farming System

A comprehensive IoT-based precision agriculture solution featuring real-time sensor monitoring, AI-powered predictions, and automated irrigation control.

![Smart Farming Dashboard](docs/images/dashboard-preview.png)

## 🌟 Features

### 🔌 IoT Sensor Network
- **ESP32-based sensor nodes** monitoring:
  - Soil moisture (capacitive sensors)
  - NPK levels (RS485 soil sensor)
  - pH levels
  - Temperature & humidity (DHT22)
  - Light intensity
  - Rainfall detection
- **MQTT communication** for real-time data transmission
- **Local decision making** with cloud override capability

### 🤖 AI & Machine Learning
- **Random Forest Classifier** for irrigation recommendations
- **Decision Tree** for crop and fertilizer suggestions
- **LSTM Neural Network** for yield prediction
- Rule-based fallbacks when models unavailable

### 🌐 Web Dashboard
- Real-time sensor data visualization
- Interactive charts and analytics
- Irrigation zone control
- Device management
- AI-powered farming assistant chatbot

### ⚙️ Backend Services
- FastAPI REST API
- MongoDB for data persistence
- Redis for caching
- MQTT broker for IoT communication
- JWT authentication
- OpenAI integration for chatbot

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React)                         │
│  Dashboard │ Sensors │ Irrigation │ Predictions │ AI Assistant  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                           │
│  Auth │ Sensors API │ Predictions │ Irrigation │ Chatbot        │
└─────────────────────────────────────────────────────────────────┘
          │              │              │              │
          ▼              ▼              ▼              ▼
    ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
    │ MongoDB  │  │  Redis   │  │   MQTT   │  │  OpenAI  │
    └──────────┘  └──────────┘  └──────────┘  └──────────┘
                                     │
                                     ▼
                        ┌────────────────────────┐
                        │   ESP32 Sensor Nodes   │
                        │  ┌──────┐  ┌──────┐    │
                        │  │Node 1│  │Node 2│... │
                        │  └──────┘  └──────┘    │
                        └────────────────────────┘
```

## 📁 Project Structure

```
smart-farming-system/
├── backend/
│   ├── app/
│   │   ├── api/           # REST API endpoints
│   │   ├── core/          # Config, database, security
│   │   ├── models/        # Pydantic schemas
│   │   └── services/      # Business logic
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # Reusable UI components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API client
│   │   └── store/         # Redux state management
│   ├── Dockerfile
│   └── package.json
├── esp32/
│   ├── include/           # Header files
│   ├── src/               # Source files
│   └── platformio.ini     # PlatformIO config
├── ml_pipeline/
│   ├── config.py          # Model parameters
│   ├── data_preprocessing.py
│   ├── train_models.py
│   ├── model_inference.py
│   └── model_evaluation.py
├── docker/
│   ├── nginx.conf
│   ├── mosquitto.conf
│   └── mongo-init.js
├── docker-compose.yml
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)
- PlatformIO (for ESP32 firmware)

### Using Docker (Recommended)

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/smart-farming-system.git
cd smart-farming-system
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your settings (especially OPENAI_API_KEY)
```

3. **Start all services**
```bash
docker-compose up -d
```

4. **Access the application**
- Dashboard: http://localhost
- API Docs: http://localhost:8000/docs
- MQTT Broker: localhost:1883

### Local Development

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm start
```

#### ESP32 Firmware
```bash
cd esp32
# Edit include/config.h with your WiFi and MQTT settings
pio run --target upload
```

## 📊 API Documentation

### Authentication
```http
POST /api/v1/auth/token
Content-Type: application/x-www-form-urlencoded

username=admin@smartfarm.com&password=admin123
```

### Sensor Data
```http
GET /api/v1/sensors/current?device_id=ESP32_001
Authorization: Bearer <token>
```

### Irrigation Control
```http
POST /api/v1/irrigation/control
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "start",
  "zone": 1,
  "duration_minutes": 30
}
```

### AI Predictions
```http
POST /api/v1/predictions/irrigation
Authorization: Bearer <token>
Content-Type: application/json

{
  "soil_moisture": 35,
  "temperature": 28,
  "humidity": 65,
  "nitrogen": 45,
  "phosphorus": 32,
  "potassium": 38,
  "ph": 6.8
}
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `JWT_SECRET_KEY` | Secret key for JWT tokens | - |
| `MONGODB_URL` | MongoDB connection string | `mongodb://localhost:27017` |
| `MQTT_BROKER` | MQTT broker hostname | `localhost` |
| `OPENAI_API_KEY` | OpenAI API key for chatbot | - |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |

### ESP32 Configuration

Edit `esp32/include/config.h`:
```cpp
#define WIFI_SSID "your-wifi-ssid"
#define WIFI_PASSWORD "your-wifi-password"
#define MQTT_BROKER "your-mqtt-broker-ip"
#define MQTT_PORT 1883
```

## 🧠 ML Models

### Irrigation Prediction
- **Model**: Random Forest Classifier
- **Input**: soil_moisture, temperature, humidity, rainfall
- **Output**: irrigate / no_irrigate

### Crop Recommendation
- **Model**: Random Forest Classifier
- **Input**: N, P, K, temperature, humidity, ph, rainfall
- **Output**: Recommended crop type

### Fertilizer Recommendation
- **Model**: Decision Tree Classifier
- **Input**: N, P, K, soil_type, crop_type
- **Output**: Recommended fertilizer

### Training Models
```bash
# Using Docker
docker-compose --profile training run ml-trainer

# Locally
cd ml_pipeline
python train_models.py
```

## 🔌 Hardware Setup

### Required Components
- ESP32 Development Board
- DHT22 Temperature/Humidity Sensor
- Capacitive Soil Moisture Sensor
- NPK Sensor (RS485)
- pH Sensor
- LDR Light Sensor
- Rain Sensor
- 4-Channel Relay Module
- 5V Solenoid Valves (for irrigation)

### Wiring Diagram
```
ESP32 Pin Connections:
├── GPIO4  → DHT22 Data
├── GPIO34 → Soil Moisture (ADC)
├── GPIO35 → pH Sensor (ADC)
├── GPIO32 → Light Sensor (ADC)
├── GPIO33 → Rain Sensor (ADC)
├── GPIO16 → NPK RX (UART)
├── GPIO17 → NPK TX (UART)
├── GPIO5  → NPK DE/RE (Direction)
├── GPIO26 → Relay Zone 1
├── GPIO27 → Relay Zone 2
├── GPIO14 → Relay Zone 3
└── GPIO12 → Relay Zone 4
```

## 📱 Mobile App (Coming Soon)
- React Native mobile application
- Push notifications for alerts
- Voice commands support

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [React](https://reactjs.org/) - UI library
- [TensorFlow](https://www.tensorflow.org/) - ML framework
- [PlatformIO](https://platformio.org/) - ESP32 development platform
- [Eclipse Mosquitto](https://mosquitto.org/) - MQTT broker

## 📧 Contact

For questions or support, please open an issue or contact:
- Email: support@smartfarm.example.com
- Discord: [Smart Farming Community](https://discord.gg/example)

---

Made with ❤️ for sustainable agriculture
