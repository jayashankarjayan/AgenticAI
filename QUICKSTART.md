# Quick Start Guide

## Setup (3 minutes)

### 1. Install Dependencies
```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.template .env
# Edit .env and add your GOOGLE_API_KEY
```

### 3. Test Setup
```bash
python test_setup.py
```

### 4. Start Server
```bash
# Option 1: Using the start script
./start.sh

# Option 2: Direct uvicorn
uvicorn main:app --reload
```

Server runs at: http://localhost:8000
API Docs: http://localhost:8000/docs

## Quick Test (1 minute)

### Using the example script:
```bash
# Terminal 1: Start server
uvicorn main:app --reload

# Terminal 2: Run example
python example_usage.py
```

### Using curl:

**1. Create tasks:**
```bash
curl -X POST http://localhost:8000/api/v1/tasks/create \
  -H "Content-Type: application/json" \
  -d '{
    "parent_ticket": "TICKET-001",
    "tasks": [
      {
        "task_name": "Setup database",
        "operator": "SYSTEMIZE",
        "has_automation": true,
        "order": 1
      },
      {
        "task_name": "Manual approval",
        "operator": "MANUAL",
        "has_automation": false,
        "order": 2
      }
    ]
  }'
```

**2. Execute workflow:**
```bash
curl -X POST http://localhost:8000/api/v1/workflows/execute \
  -H "Content-Type: application/json" \
  -d '{
    "parent_ticket": "TICKET-001",
    "async_mode": false
  }'
```

**3. Check status:**
```bash
curl http://localhost:8000/api/v1/workflows/TICKET-001/status
```

**4. Update MANUAL task:**
```bash
curl -X POST http://localhost:8000/api/v1/tasks/1/status \
  -H "Content-Type: application/json" \
  -d '{
    "status": "completed",
    "changed_by": "user@example.com",
    "worknotes": "Approved"
  }'
```

## Understanding the System

### Task Operators

1. **SYSTEMIZE**
   - `has_automation: true` → Agent auto-completes
   - `has_automation: false` → Sends notification, waits for manual update

2. **MANUAL**
   - Always requires external status update
   - Agent sends REST notification
   - Use API to update status when done

3. **PARALLELIZE**
   - Multiple tasks run concurrently
   - Each task processes independently

### Workflow Flow

```
Parent Ticket Created
    ↓
Tasks Created (ordered by order_index)
    ↓
Workflow Executed
    ↓
Phase 1: PARALLELIZE tasks (concurrent)
    ↓
Phase 2: SYSTEMIZE tasks (sequential loop)
    ↓
Phase 3: MANUAL tasks (sequential, wait for external updates)
    ↓
Workflow Complete
```

### Status Transitions

```
to_do → in_progress → completed
```

## Customization

### 1. Connect Your Automation Platform

Edit `services/automation_service.py`:

```python
async def check_automation(self, task_id, task_name, ...):
    # Replace stub with your automation API
    response = await client.get(f"{YOUR_API}/jobs/{task_id}/status")
    return AutomationResult(
        completed=response.json()["status"] == "completed",
        message=response.json().get("message"),
    )
```

### 2. Customize Notification Endpoint

Set in `.env`:
```bash
DEFAULT_NOTIFICATION_ENDPOINT=https://your-webhook.com/api/notify
```

### 3. Change Database

SQLite → PostgreSQL:
```bash
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname
```

## Troubleshooting

### Port already in use
```bash
# Change in .env
API_PORT=8001
```

### Database issues
```bash
rm -rf data/
python test_setup.py
```

### Import errors
```bash
pip install --upgrade -r requirements.txt
```

## Next Steps

1. **Explore API Docs**: http://localhost:8000/docs
2. **Run Tests**: `pytest` (after adding tests)
3. **Integrate Automation**: Edit `services/automation_service.py`
4. **Add Monitoring**: Integrate with your logging/monitoring system
5. **Production Deploy**: Use gunicorn/Docker for production

## Support

- Check README.md for detailed documentation
- Review example_usage.py for API usage examples
- Visit API docs for interactive testing
