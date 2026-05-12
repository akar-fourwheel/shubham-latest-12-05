# Shubham Motors AI Agent - Production Deployment Runbook

## Objective

Deploy the app to AWS in production mode with security, low-latency hybrid AI routing, and operational monitoring.

---

## 1) Architecture (Recommended for current scale)

- One EC2 instance (Ubuntu 22.04)
- Nginx reverse proxy with HTTPS
- Python app as systemd service
- Single app instance only (important because scheduler and active call state are in-process)

---

## 2) Pre-deployment checklist

- [ ] Rotate all exposed secrets and generate fresh keys.
- [ ] Confirm production domain (example: `ai.yourdomain.com`).
- [ ] Confirm Exotel webhook URLs will point to production domain.
- [ ] Ensure ffmpeg is available on host.
- [ ] Ensure billing limits/alerts are enabled on AWS and API providers.

---

## 3) Required environment variables

Create `/opt/shubham-ai/.env`:

```env
# Exotel
EXOTEL_API_KEY=
EXOTEL_API_TOKEN=
EXOTEL_ACCOUNT_SID=shubhammotors1
EXOTEL_PHONE_NUMBER=01414937655
EXOTEL_SUBDOMAIN=api.exotel.com
EXOTEL_APP_ID=1186396

# Voice + AI
SARVAM_API_KEY=
GEMINI_API_KEY=
DEEPGRAM_API_KEY=

# App
PUBLIC_URL=https://ai.yourdomain.com
PORT=8000
ADMIN_API_TOKEN=<strong_random_value>
EXOTEL_WEBHOOK_TOKEN=

# Hybrid controls (token and cost optimization)
MAX_LLM_TURNS_PER_CALL=2
MAX_AI_TURNS_PER_CALL=3
BARGE_IN_MIN_BYTES=4000

# Performance + limits
THREAD_POOL_SIZE=16
STT_TIMEOUT_SEC=6.0
LLM_TIMEOUT_SEC=5.0
TTS_TIMEOUT_SEC=5.0
RECORDING_DOWNLOAD_TIMEOUT=6.0
MAX_UPLOAD_MB=8
```

---

## 4) Server setup commands (EC2)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg nginx certbot python3-certbot-nginx
```

```bash
cd /opt
sudo mkdir -p shubham-ai
sudo chown $USER:$USER shubham-ai
cd shubham-ai
```

Copy project files into `/opt/shubham-ai`, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m py_compile *.py
```

---

## 5) systemd service setup

Create `/etc/systemd/system/shubham-ai.service`:

```ini
[Unit]
Description=Shubham Motors AI Agent
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/shubham-ai
EnvironmentFile=/opt/shubham-ai/.env
ExecStart=/opt/shubham-ai/.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Apply:

```bash
sudo systemctl daemon-reload
sudo systemctl enable shubham-ai
sudo systemctl start shubham-ai
sudo systemctl status shubham-ai
```

---

## 6) Nginx + HTTPS

Create `/etc/nginx/sites-available/shubham-ai`:

```nginx
server {
    listen 80;
    server_name ai.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

Enable and validate:

```bash
sudo ln -s /etc/nginx/sites-available/shubham-ai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

Install TLS:

```bash
sudo certbot --nginx -d ai.yourdomain.com
```

---

## 7) Exotel production mapping

Set Exotel callbacks to:

- Incoming: `https://ai.yourdomain.com/call/incoming`
- Outbound handler: `https://ai.yourdomain.com/call/handler`
- Status callback: `https://ai.yourdomain.com/call/status`

---

## 8) Access and security

- Dashboard URL:
  - `https://ai.yourdomain.com/dashboard?admin_token=<ADMIN_API_TOKEN>`
- Admin write APIs require:
  - header `x-admin-token: <ADMIN_API_TOKEN>`

Optional webhook secret:

- If `EXOTEL_WEBHOOK_TOKEN` is set, app expects header `x-webhook-token`.
- If Exotel cannot send custom headers directly, keep this empty or inject header via API gateway/reverse proxy.

---

## 9) Post-deploy one-time tasks

### Import historical memory into local brain

```bash
curl -X POST "https://ai.yourdomain.com/api/brain/rebuild" \
  -H "x-admin-token: <ADMIN_API_TOKEN>"
```

### Check hybrid usage metrics

```bash
curl -X POST "https://ai.yourdomain.com/api/metrics/hybrid" \
  -H "x-admin-token: <ADMIN_API_TOKEN>"
```

---

## 10) Go-live test plan (must pass)

- [ ] `GET /health` returns ok.
- [ ] Dashboard opens with admin token.
- [ ] Lead add/import works with token header.
- [ ] Offer upload works for PDF/Excel/Image.
- [ ] Outbound call trigger works.
- [ ] Incoming call flow works.
- [ ] Barge-in works (customer interrupts AI and AI listens immediately).
- [ ] Hybrid metrics counters increase correctly.
- [ ] Call status updates lead and schedules follow-up.

---

## 11) Operational commands

```bash
sudo systemctl restart shubham-ai
sudo systemctl status shubham-ai
journalctl -u shubham-ai -f
sudo nginx -t && sudo systemctl reload nginx
```

---

## 12) Changes implemented in code (for learning)

### New files

- `security.py`
  - Admin token validation
  - Optional webhook token verification

- `sentence_utils.py`
  - Ensures complete sentence output for voice safety

- `knowledge_store.py`
  - Local SQLite memory brain with FTS search
  - Stores successful/failed call learnings

- `hybrid_router.py`
  - Rules-first response routing (FAQ and offers)
  - LLM fallback only when deterministic routing misses

- `learning_importer.py`
  - Imports historical call logs into brain memory

### Updated files

- `main.py`
  - Startup config warnings and brain initialization
  - Security guards on admin/write routes
  - Safe file upload naming and size limits
  - Hybrid routing integrated in call and websocket flows
  - LLM turn budgets and human handoff trigger
  - Barge-in handling to stop AI playback on customer interruption
  - Hybrid metrics tracking and API endpoint
  - Robust cleanup and duration parsing updates

- `agent.py`
  - Memory context injection from local brain
  - Complete sentence shaping
  - LLM generation tuned for short phone-safe output

- `voice.py`
  - Removed Groq path from runtime
  - Sarvam STT/TTS primary with Deepgram fallback

- `call_handler.py`
  - Session counters for hybrid policy
  - Human handoff escalation propagation
  - Stores ended-call learnings to brain

- `config.py`
  - New security/hybrid tuning variables
  - Updated validation rules for production

- `requirements.txt`
  - Removed Groq dependency

- `README.md`
  - Production setup, hybrid strategy, learning import, metrics usage

### Removed files

- `groq_client.py`
- `voice_groq.py`
- `call_handler_groq.py`

---

## 13) Known limitations and next-phase changes for coder

1. Read-only GET endpoints (`/api/leads`, `/api/stats`, `/api/active-calls`) are still open for backward compatibility; protect them if strict compliance is needed.
2. Scheduler and active call state are in-process. For horizontal scaling:
   - move scheduler to separate worker,
   - move call/session state to Redis.
3. Add periodic backup for:
   - `data/brain.db`
   - `data/leads.json`
   - `data/calls.json`
4. Add cloud monitoring (CloudWatch dashboards + alarms).
5. Add load and failover testing before scaling.

---

## 14) Final handover status

- Build is compile-checked.
- Lint checks passed after modifications.
- Ready for controlled production rollout.
