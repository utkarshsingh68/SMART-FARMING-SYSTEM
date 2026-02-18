# Deployment Guide

This guide covers deploying the Smart Farming System in various environments.

## Table of Contents
1. [Docker Deployment](#docker-deployment)
2. [Cloud Deployment](#cloud-deployment)
3. [Manual Deployment](#manual-deployment)
4. [ESP32 Deployment](#esp32-deployment)
5. [Security Considerations](#security-considerations)

---

## Docker Deployment

### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+
- 4GB RAM minimum
- 20GB disk space

### Quick Start

1. **Clone and configure**
```bash
git clone https://github.com/yourusername/smart-farming-system.git
cd smart-farming-system
cp .env.example .env
```

2. **Edit environment variables**
```bash
nano .env
```

Required variables:
```env
JWT_SECRET_KEY=your-very-long-secret-key-at-least-32-chars
MONGO_ROOT_PASSWORD=secure-mongodb-password
OPENAI_API_KEY=sk-your-openai-api-key
```

3. **Start services**
```bash
docker-compose up -d
```

4. **Verify deployment**
```bash
docker-compose ps
docker-compose logs -f
```

### Service URLs
- Frontend: http://localhost
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- MongoDB: localhost:27017
- Redis: localhost:6379
- MQTT: localhost:1883

### Scaling

Scale specific services:
```bash
docker-compose up -d --scale backend=3
```

---

## Cloud Deployment

### AWS Deployment

#### Using ECS (Elastic Container Service)

1. **Push images to ECR**
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com

docker build -t smart-farm-backend -f backend/Dockerfile .
docker tag smart-farm-backend:latest <account>.dkr.ecr.us-east-1.amazonaws.com/smart-farm-backend:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/smart-farm-backend:latest
```

2. **Create ECS Task Definition**
```json
{
  "family": "smart-farm",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "<account>.dkr.ecr.us-east-1.amazonaws.com/smart-farm-backend:latest",
      "portMappings": [{"containerPort": 8000}],
      "environment": [
        {"name": "MONGODB_URL", "value": "mongodb://..."},
        {"name": "REDIS_URL", "value": "redis://..."}
      ]
    }
  ]
}
```

3. **Use AWS managed services**
- MongoDB → Amazon DocumentDB
- Redis → Amazon ElastiCache
- MQTT → AWS IoT Core

### Google Cloud Platform

```bash
# Build and push
gcloud builds submit --tag gcr.io/PROJECT_ID/smart-farm-backend

# Deploy to Cloud Run
gcloud run deploy smart-farm-backend \
  --image gcr.io/PROJECT_ID/smart-farm-backend \
  --platform managed \
  --allow-unauthenticated
```

### DigitalOcean

```bash
# Create droplet
doctl compute droplet create smart-farm \
  --size s-2vcpu-4gb \
  --image docker-20-04

# SSH and deploy
ssh root@<droplet-ip>
git clone https://github.com/yourusername/smart-farming-system.git
cd smart-farming-system
docker-compose up -d
```

---

## Manual Deployment

### Backend Setup

1. **Install dependencies**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv mongodb redis-server

# Install MongoDB
wget -qO - https://www.mongodb.org/static/pgp/server-6.0.asc | sudo apt-key add -
echo "deb [ arch=amd64,arm64 ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/6.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-6.0.list
sudo apt update
sudo apt install mongodb-org
sudo systemctl start mongod
```

2. **Setup Python environment**
```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. **Configure systemd service**
```bash
sudo nano /etc/systemd/system/smart-farm-backend.service
```

```ini
[Unit]
Description=Smart Farm Backend
After=network.target mongodb.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/smart-farming-system/backend
Environment="PATH=/opt/smart-farming-system/backend/venv/bin"
ExecStart=/opt/smart-farming-system/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable smart-farm-backend
sudo systemctl start smart-farm-backend
```

### Frontend Setup

1. **Build frontend**
```bash
cd frontend
npm install
npm run build
```

2. **Configure Nginx**
```bash
sudo apt install nginx
sudo nano /etc/nginx/sites-available/smart-farm
```

```nginx
server {
    listen 80;
    server_name smartfarm.example.com;

    root /opt/smart-farming-system/frontend/build;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/smart-farm /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### MQTT Broker Setup

```bash
sudo apt install mosquitto mosquitto-clients
sudo nano /etc/mosquitto/conf.d/smart-farm.conf
```

```conf
listener 1883
allow_anonymous false
password_file /etc/mosquitto/passwd
```

```bash
sudo mosquitto_passwd -c /etc/mosquitto/passwd mqtt_user
sudo systemctl restart mosquitto
```

---

## ESP32 Deployment

### Prerequisites
- PlatformIO IDE or CLI
- USB-to-Serial driver for your board

### Configuration

1. **Edit config.h**
```cpp
// esp32/include/config.h
#define WIFI_SSID "your-wifi-name"
#define WIFI_PASSWORD "your-wifi-password"
#define MQTT_BROKER "your-server-ip-or-domain"
#define MQTT_PORT 1883
#define MQTT_USERNAME "mqtt_user"
#define MQTT_PASSWORD "mqtt_password"
#define DEVICE_ID "ESP32_FIELD_001"
```

2. **Build and upload**
```bash
cd esp32
pio run --target upload
```

3. **Monitor serial output**
```bash
pio device monitor
```

### OTA Updates

Enable OTA updates by adding to `main.cpp`:
```cpp
#include <ArduinoOTA.h>

void setup() {
    // ... existing setup code ...
    
    ArduinoOTA.setHostname("smart-farm-node-1");
    ArduinoOTA.setPassword("ota-password");
    ArduinoOTA.begin();
}

void loop() {
    ArduinoOTA.handle();
    // ... existing loop code ...
}
```

---

## Security Considerations

### SSL/TLS Configuration

1. **Get SSL certificate (Let's Encrypt)**
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d smartfarm.example.com
```

2. **Configure MQTT with TLS**
```conf
listener 8883
cafile /etc/mosquitto/certs/ca.crt
certfile /etc/mosquitto/certs/server.crt
keyfile /etc/mosquitto/certs/server.key
require_certificate true
```

### Firewall Rules

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8883/tcp  # MQTT TLS
sudo ufw enable
```

### Environment Security

- Never commit `.env` files
- Use secrets management (AWS Secrets Manager, HashiCorp Vault)
- Rotate JWT secret keys periodically
- Use strong MongoDB passwords
- Enable MongoDB authentication

### Backup Strategy

```bash
# MongoDB backup
mongodump --out /backup/mongodb/$(date +%Y%m%d)

# Automated backup cron
0 2 * * * /usr/bin/mongodump --out /backup/mongodb/$(date +\%Y\%m\%d) && find /backup/mongodb -mtime +7 -delete
```

---

## Monitoring

### Health Checks

```bash
# Backend health
curl http://localhost:8000/health

# MongoDB status
mongosh --eval "db.adminCommand('ping')"

# Redis status
redis-cli ping

# MQTT status
mosquitto_sub -t '$SYS/#' -C 1
```

### Logging

View logs:
```bash
# Docker
docker-compose logs -f backend

# Systemd
journalctl -u smart-farm-backend -f
```

### Prometheus Metrics (Optional)

Add to backend for metrics:
```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

---

## Troubleshooting

### Common Issues

**Backend won't start:**
```bash
# Check logs
docker-compose logs backend

# Verify MongoDB connection
docker exec -it smart-farm-mongodb mongosh
```

**MQTT connection failed:**
```bash
# Test MQTT connectivity
mosquitto_sub -h localhost -t test -v

# Check broker logs
docker-compose logs mosquitto
```

**ESP32 not connecting:**
- Verify WiFi credentials
- Check MQTT broker accessibility
- Monitor serial output for errors

### Support

For additional help:
- GitHub Issues: https://github.com/yourusername/smart-farming-system/issues
- Documentation: https://docs.smartfarm.example.com
- Community Discord: https://discord.gg/smartfarm
