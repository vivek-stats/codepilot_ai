# CodePilot AI — Cloud Deployment & Production Operations Guide (Stage 6)

This document provides complete instructions for deploying, hardening, and maintaining CodePilot AI on a cloud Linux VPS (Ubuntu 22.04/24.04 LTS or Debian 12).

---

## 1. Architecture Overview

CodePilot AI is designed for single-server containerized deployment using Docker Compose:

```
                      Internet (Port 80 / 443)
                                  │
                                  ▼
               ┌─────────────────────────────────────┐
               │    Caddy Reverse Proxy (HTTPS/TLS)   │
               └──────────────┬───────────────┬──────┘
                              │               │
            /api/*, /health,  │               │ /* (Dashboard UI)
            /ready, /docs     ▼               ▼
                   ┌───────────────┐  ┌───────────────┐
                   │FastAPI Backend│  │Next.js Frontend│
                   │  (Port 8000)  │  │  (Port 3000)  │
                   └───────┬───────┘  └───────────────┘
                           │
       ┌───────────────────┼───────────────────┐
       ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌─────────────────┐
│Persistent    │   │Host Docker   │   │Ollama (Internal)│
│Volume (Data) │   │Socket Engine │   │Qwen2.5-Coder:3B │
│runs.json etc │   │(/var/run/...)│   │  (Port 11434)   │
└──────────────┘   └───────┬──────┘   └─────────────────┘
                           ▼
               ┌───────────────────────┐
               │ Isolated Solution     │
               │ Runner Containers     │
               │ (--network none,      │
               │  read-only root,      │
               │  nobody user, caps)   │
               └───────────────────────┘
```

### Trust Boundaries & Network Isolation
* **Public Tier:** Only ports `80` (HTTP redirect) and `443` (HTTPS) are exposed to the public internet through Caddy.
* **Internal Tier:** Ports `8000` (FastAPI), `3000` (Next.js), and `11434` (Ollama) communicate solely within the Docker Compose bridge network and are never exposed publicly.
* **Docker Sandbox:** Sibling runner containers spawned for Python, Java, C++, and TypeScript validation run with `--network none`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, `--read-only`, and resource limits. The Docker socket is mounted into the backend exclusively for container management and is never mounted into untrusted solution containers.

---

## 2. Server Sizing & Hardware Requirements

### Hosting Ollama on the Same VPS (CPU Inference)
* **CPU:** 4 vCPUs minimum (Intel/AMD x86_64 or ARM64)
* **RAM:** 8 GB minimum (16 GB recommended to prevent Out-Of-Memory termination during concurrent model execution and Docker builds)
* **Disk:** 30 GB SSD / NVMe storage
* **Operating System:** Ubuntu 22.04 LTS / 24.04 LTS or Debian 12

### Hosting Ollama on a Separate Remote GPU Host
If your VPS has limited RAM (e.g. 2–4 GB), point CodePilot AI to a remote trusted Ollama endpoint:
* **VPS Resources:** 2 vCPUs, 4 GB RAM, 20 GB SSD
* **Configuration:** Set `LLM_BASE_URL=http://your-gpu-server-ip:11434/v1` in `.env`.

---

## 3. VPS Prerequisites & Initial Server Hardening

Log in to your newly provisioned Linux server via SSH:

```bash
ssh root@YOUR_SERVER_IP
```

### 3.1. Create a Non-Root Admin User
```bash
adduser codepilot
usermod -aG sudo codepilot
su - codepilot
```

### 3.2. Update System Packages
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl git ufw ca-certificates gnupg tar
```

### 3.3. Configure Firewall (UFW)
Only allow SSH, HTTP, and HTTPS:
```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp comment 'SSH'
sudo ufw allow 80/tcp comment 'HTTP (Let\'s Encrypt)'
sudo ufw allow 443/tcp comment 'HTTPS'
sudo ufw enable
sudo ufw status
```

### 3.4. Install Docker Engine & Compose Plugin
```bash
# Add Docker official GPG key & repo
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Grant your user docker privileges
sudo usermod -aG docker codepilot
newgrp docker
docker version
```

---

## 4. DNS Configuration

Before launching with HTTPS:
1. Log into your domain registrar or DNS provider (Cloudflare, Namecheap, Route53, etc.).
2. Create an **A record**:
   * **Host / Name:** `codepilot` (or `@` for apex)
   * **Value / Points to:** `YOUR_SERVER_IP`
   * **TTL:** Auto or 300s
3. Confirm DNS resolution from your terminal:
   ```bash
   dig +short codepilot.yourdomain.com
   ```

---

## 5. Repository Setup & Environment Configuration

### 5.1. Clone Repository
```bash
git clone https://github.com/your-username/codepilot-ai.git
cd codepilot-ai
```

### 5.2. Prepare Environment File
```bash
cp .env.example .env
chmod 600 .env
```

### 5.3. Generate Production Keys
Generate two distinct cryptographic keys:

```bash
# 1. API Agent Authentication Key (32 bytes hex)
openssl rand -hex 32

# 2. Authenticated Credential Encryption Key (Fernet 32-byte url-safe base64)
python3 -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
```

Edit `.env` using your editor (`nano .env`) and configure:
```dotenv
DOMAIN=codepilot.yourdomain.com
ACME_EMAIL=your-email@example.com

APP_ENV=production
AGENT_API_KEY=YOUR_GENERATED_HEX_KEY
CREDENTIAL_ENCRYPTION_KEY=YOUR_GENERATED_FERNET_KEY

CORS_ORIGINS=https://codepilot.yourdomain.com

SCHEDULER_ENABLED=true
SCHEDULER_TIMEZONE=Asia/Kolkata
SCHEDULER_HOUR=9
SCHEDULER_MINUTE=0

LLM_BASE_URL=http://ollama:11434/v1
LLM_MODEL=qwen2.5-coder:3b
LLM_API_KEY=ollama
```

---

## 6. Pre-pull Solution Runner Images

CodePilot AI validates generated solutions inside isolated containers. Pre-pull the runtime images on the host so validation never blocks:

```bash
docker pull python:3.12-alpine
docker pull eclipse-temurin:17-jdk-alpine
docker pull gcc:14
docker pull node:22-alpine
```

---

## 7. Launching CodePilot AI

### Option A: Standard Deployment with Bundled Ollama
```bash
docker compose --profile with-ollama up -d --build
```

Download the coding model into the internal Ollama container:
```bash
docker exec -it codepilot-ollama ollama pull qwen2.5-coder:3b
```

### Option B: Deployment with External / Remote Ollama
If using an external GPU host, start without the Ollama profile:
```bash
docker compose up -d --build
```

---

## 8. Verification & Diagnostics

### 8.1. Check Container Health
```bash
docker compose ps
```
All services (`codepilot-caddy`, `codepilot-backend`, `codepilot-frontend`, `codepilot-ollama`) should show `Up (healthy)`.

### 8.2. Run Deployment Verifier
```bash
python3 scripts/verify_deployment.py http://localhost:8000
```
Or verify through the public domain:
```bash
python3 scripts/verify_deployment.py https://codepilot.yourdomain.com
```

Expected output:
```
======================================================================
CodePilot AI Deployment Verification: https://codepilot.yourdomain.com
======================================================================
[OK] Liveness Probe (/health) returned HTTP 200
     Stage: 6
     Environment: production
     Storage: json_files
     Docker Available: True
     Scheduler Time: 2026-10-28T15:30:00+05:30
[OK] Readiness Probe (/ready) returned HTTP 200
     Storage Status: ok
     Docker Sandbox: connected
     LLM Reachable: True
     LLM Model Ready: True
     Scheduler Running: True
[OK] Catalog API (/api/problems) returned HTTP 200
     Catalog Problems Count: 10
[OK] User Preferences API (/api/preferences) returned HTTP 200
======================================================================
RESULT: DEPLOYMENT VERIFICATION PASSED
```

---

## 9. Backup & Disaster Recovery

All persistent history, selection rationales, practice preferences, and encrypted credentials reside in the named volume `codepilot_app_data`.

### 9.1. Create a Snapshot
```bash
chmod +x scripts/backup_data.sh
./scripts/backup_data.sh
```
Archives are saved to `./backups/codepilot_backup_YYYYMMDD_HHMMSSZ.tar.gz`.

### 9.2. Automated Daily Cron Backup
Add to crontab (`crontab -e`):
```cron
0 2 * * * cd /home/codepilot/codepilot-ai && ./scripts/backup_data.sh >> /var/log/codepilot-backup.log 2>&1
```

### 9.3. Restore from Backup
```bash
chmod +x scripts/restore_data.sh
./scripts/restore_data.sh ./backups/codepilot_backup_20261028_120000Z.tar.gz
docker compose restart backend
```

---

## 10. Application Updates & Zero-Downtime Rollback

### Updating the Code
```bash
git pull origin main
docker compose up -d --build
```

### Fast Rollback
If an issue occurs in a newly deployed commit:
```bash
git checkout <PREVIOUS_STABLE_COMMIT_HASH>
docker compose up -d --build
```

---

## 11. Production Troubleshooting

| Symptom | Probable Cause | Resolution |
| :--- | :--- | :--- |
| **`failed to connect to docker API`** | Backend container cannot access `/var/run/docker.sock` | Confirm volume mount in `docker-compose.yml` and check socket permissions: `sudo chmod 666 /var/run/docker.sock` or match group ID. |
| **`LLM Model Ready: False`** | Model not downloaded in Ollama | Run `docker exec -it codepilot-ollama ollama pull qwen2.5-coder:3b` and verify with `docker exec -it codepilot-ollama ollama list`. |
| **Caddy SSL certificate failure** | DNS `A` record not resolved to VPS IP | Check `dig +short $DOMAIN`. Ensure ports 80 and 443 are not blocked by cloud provider security groups (AWS Security Groups / DigitalOcean Firewall). |
| **OOM Killer kills Ollama** | Insufficient server RAM | Allocate 4 GB swap (`sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`) or point to external GPU host. |
| **Scheduled run didn't execute** | Server was powered off during 09:00 | Offline runs are skipped by design. Run on-demand from dashboard or `POST /api/run`. Check timezone with `curl http://localhost:8000/health`. |
