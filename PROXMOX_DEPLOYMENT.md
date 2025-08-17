# 🐳 Proxmox + Docker Deployment Guide

## 📋 Prerequisites

- Proxmox VE 7.x or 8.x
- Docker installed on the target VM/Container
- At least 2GB RAM available
- 10GB+ storage space

## 🚀 Quick Start

### **1. Build Docker Image**
```bash
# Clone the repository
git clone https://github.com/your-repo/trashcan-detect.git
cd trashcan-detect

# Build the Docker image
docker-compose build

# Or build manually
docker build -t trashcan-detection:latest .
```

### **2. Test the Container**
```bash
# Test single detection
docker run --rm -v $(pwd)/screenshots:/app/screenshots trashcan-detection:latest --single

# Test Home Assistant discovery
docker run --rm -v $(pwd)/screenshots:/app/screenshots trashcan-detection:latest --force-discovery
```

### **3. Start the Service**
```bash
# Start in continuous mode
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f
```

## ⏰ Scheduling Options

### **Option 1: Cron + Docker (Recommended)**

#### **1. Make the scheduling script executable**
```bash
chmod +x docker-schedule.sh
```

#### **2. Add to crontab**
```bash
crontab -e

# Add this line to run at 6 AM daily:
0 6 * * * /path/to/trashcan-detect/docker-schedule.sh >> /var/log/trashcan-detection.log 2>&1
```

#### **3. Test the cron job**
```bash
# Test manually
./docker-schedule.sh

# Check cron logs
tail -f /var/log/trashcan-detection.log
```

### **Option 2: Systemd Timer + Docker**

#### **1. Create systemd service**
```bash
sudo nano /etc/systemd/system/trashcan-detection-docker.service
```

**Content:**
```ini
[Unit]
Description=Trashcan Detection Docker Service
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
User=your-username
WorkingDirectory=/path/to/trashcan-detect
ExecStart=/path/to/trashcan-detect/docker-schedule.sh
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

#### **2. Create systemd timer**
```bash
sudo nano /etc/systemd/system/trashcan-detection-docker.timer
```

**Content:**
```ini
[Unit]
Description=Run Trashcan Detection Docker at 6 AM
Requires=trashcan-detection-docker.service

[Timer]
OnCalendar=*-*-* 06:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

#### **3. Enable and start**
```bash
sudo systemctl daemon-reload
sudo systemctl enable trashcan-detection-docker.timer
sudo systemctl start trashcan-detection-docker.timer
```

### **Option 3: Docker Cron Container**

#### **1. Create docker-cron service**
```bash
# Add to docker-compose.yml
  cron:
    image: alpine:latest
    container_name: trashcan-cron
    restart: unless-stopped
    volumes:
      - ./docker-schedule.sh:/docker-schedule.sh:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro
    command: >
      sh -c "
        apk add --no-cache docker-cli &&
        echo '0 6 * * * /docker-schedule.sh' > /etc/crontabs/root &&
        crond -f -d 8
      "
    profiles:
      - cron
```

## 🔧 Configuration

### **1. Update config.py**
```bash
# Edit the configuration file
nano config.py

# Update these values:
RTSP_URL = "rtsp://username:password@your-camera-ip:554/stream"
MQTT_BROKER = "your-mqtt-broker-ip"
MQTT_USERNAME = "your-mqtt-username"
MQTT_PASSWORD = "your-mqtt-password"
```

### **2. Environment Variables**
```bash
# Create .env file
nano .env

# Add your configuration
RTSP_URL=rtsp://username:password@camera-ip:554/stream
MQTT_BROKER=mqtt-broker-ip
MQTT_USERNAME=mqtt-username
MQTT_PASSWORD=mqtt-password
TZ=America/New_York
```

## 📊 Monitoring

### **1. Check Container Status**
```bash
# View running containers
docker-compose ps

# View logs
docker-compose logs -f trashcan-detection

# Check health status
docker-compose exec trashcan-detection docker-healthcheck
```

### **2. Resource Usage**
```bash
# Check resource usage
docker stats trashcan-detection

# Check disk usage
docker system df
```

### **3. Logs and Debugging**
```bash
# View application logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f trashcan-detection

# Access container shell
docker-compose exec trashcan-detection bash
```

## 🛠️ Maintenance

### **1. Update the System**
```bash
# Pull latest code
git pull

# Rebuild image
docker-compose build --no-cache

# Restart services
docker-compose down
docker-compose up -d
```

### **2. Backup and Restore**
```bash
# Backup screenshots
tar -czf screenshots-backup-$(date +%Y%m%d).tar.gz screenshots/

# Backup configuration
cp config.py config-backup-$(date +%Y%m%d).py

# Restore from backup
tar -xzf screenshots-backup-20241201.tar.gz
cp config-backup-20241201.py config.py
```

### **3. Cleanup**
```bash
# Remove old images
docker image prune -f

# Remove old containers
docker container prune -f

# Remove old volumes
docker volume prune -f

# Full cleanup
docker system prune -a -f
```

## 🚨 Troubleshooting

### **1. Container Won't Start**
```bash
# Check logs
docker-compose logs

# Check Docker daemon
sudo systemctl status docker

# Check disk space
df -h
```

### **2. RTSP Connection Issues**
```bash
# Test RTSP connection
docker run --rm --network host trashcan-detection:latest --single

# Check network connectivity
docker exec trashcan-detection ping your-camera-ip
```

### **3. MQTT Connection Issues**
```bash
# Test MQTT connection
docker run --rm trashcan-detection:latest --force-discovery

# Check MQTT broker
docker exec mosquitto-broker mosquitto_pub -h localhost -t test -m "test"
```

## 📈 Performance Optimization

### **1. Resource Limits**
```yaml
# In docker-compose.yml
deploy:
  resources:
    limits:
      memory: 2G
      cpus: '1.0'
    reservations:
      memory: 512M
      cpus: '0.5'
```

### **2. Log Rotation**
```yaml
# In docker-compose.yml
logging:
  driver: "json-file"
  options:
    max-size: "50m"
    max-file: "5"
```

### **3. Health Checks**
```yaml
# In docker-compose.yml
healthcheck:
  test: ["CMD", "python3", "-c", "import cv2; print('OpenCV working')"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

## 🎯 Best Practices

1. **Use volumes** for persistent data (screenshots, logs)
2. **Set resource limits** to prevent container from consuming all resources
3. **Use health checks** to monitor container health
4. **Implement log rotation** to prevent disk space issues
5. **Use restart policies** for automatic recovery
6. **Monitor resource usage** regularly
7. **Backup configuration** and data regularly
8. **Test updates** in staging environment first

## 🔗 Useful Commands

```bash
# Quick status check
docker-compose ps && docker-compose logs --tail=20

# Restart service
docker-compose restart trashcan-detection

# View real-time logs
docker-compose logs -f --tail=100

# Access container
docker-compose exec trashcan-detection bash

# Check disk usage
docker system df -v

# Update and restart
git pull && docker-compose build && docker-compose up -d
```
