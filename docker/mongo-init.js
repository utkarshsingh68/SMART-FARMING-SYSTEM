// MongoDB Initialization Script
// Creates database, collections, and indexes for Smart Farming System

// Switch to the smart_farming database
db = db.getSiblingDB('smart_farming');

// Create collections with validation
db.createCollection('users', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['email', 'hashed_password', 'created_at'],
            properties: {
                email: {
                    bsonType: 'string',
                    description: 'User email address'
                },
                hashed_password: {
                    bsonType: 'string',
                    description: 'Hashed password'
                },
                full_name: {
                    bsonType: 'string',
                    description: 'User full name'
                },
                role: {
                    enum: ['admin', 'user', 'viewer'],
                    description: 'User role'
                },
                is_active: {
                    bsonType: 'bool',
                    description: 'Whether user is active'
                },
                created_at: {
                    bsonType: 'date',
                    description: 'Creation timestamp'
                }
            }
        }
    }
});

db.createCollection('sensor_readings');
db.createCollection('devices');
db.createCollection('irrigation_logs');
db.createCollection('predictions');
db.createCollection('alerts');
db.createCollection('chat_history');

// Create indexes for optimal query performance

// Users collection indexes
db.users.createIndex({ email: 1 }, { unique: true });
db.users.createIndex({ created_at: -1 });

// Sensor readings indexes (optimized for time-series queries)
db.sensor_readings.createIndex({ device_id: 1, timestamp: -1 });
db.sensor_readings.createIndex({ timestamp: -1 });
db.sensor_readings.createIndex({ field_id: 1, timestamp: -1 });

// Devices collection indexes
db.devices.createIndex({ device_id: 1 }, { unique: true });
db.devices.createIndex({ status: 1 });
db.devices.createIndex({ last_seen: -1 });

// Irrigation logs indexes
db.irrigation_logs.createIndex({ zone: 1, timestamp: -1 });
db.irrigation_logs.createIndex({ timestamp: -1 });
db.irrigation_logs.createIndex({ device_id: 1, timestamp: -1 });

// Predictions collection indexes
db.predictions.createIndex({ type: 1, timestamp: -1 });
db.predictions.createIndex({ timestamp: -1 });
db.predictions.createIndex({ device_id: 1, type: 1, timestamp: -1 });

// Alerts collection indexes
db.alerts.createIndex({ severity: 1, created_at: -1 });
db.alerts.createIndex({ acknowledged: 1, created_at: -1 });
db.alerts.createIndex({ device_id: 1, created_at: -1 });

// Chat history indexes
db.chat_history.createIndex({ session_id: 1, timestamp: -1 });
db.chat_history.createIndex({ user_id: 1, timestamp: -1 });

// Create default admin user (password: admin123)
// In production, change this password immediately!
db.users.insertOne({
    email: 'admin@smartfarm.com',
    hashed_password: '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qQ9r5QK6k6k6k6', // admin123
    full_name: 'System Administrator',
    role: 'admin',
    is_active: true,
    created_at: new Date(),
    updated_at: new Date()
});

print('MongoDB initialization completed successfully!');
print('Collections created: users, sensor_readings, devices, irrigation_logs, predictions, alerts, chat_history');
print('Default admin user created: admin@smartfarm.com');
