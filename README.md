# AgenticAI - Google ADK Task Management System

A Google Agent Development Kit (ADK) based task orchestration system that manages workflows using LoopAgent, SequenceAgent, and ParallelAgent. The system handles tasks with three operator types (SYSTEMIZE, PARALLELIZE, MANUAL) through a FastAPI REST API with SQLite persistence.

## Features

- **Multi-Agent Architecture**: LoopAgent for iterative tasks, SequenceAgent for ordered execution, ParallelAgent for concurrent tasks
- **Three Task Operators**:
  - `SYSTEMIZE`: Auto-transitions if automation is available
  - `MANUAL`: Requires user notification and approval
  - `PARALLELIZE`: Executes multiple tasks concurrently
- **Session Management**: Each parent_ticket creates an isolated ADK session
- **REST API**: Full FastAPI implementation with auto-generated docs
- **Status Flow**: to_do → in_progress → completed with full audit trail
- **SQLite Database**: Embedded database with async support

## Project Structure

```
AgenticAI/
├── config/          # Configuration and settings
├── database/        # SQLAlchemy models and schemas
├── services/        # Business logic layer
├── agents/          # ADK agents implementation
├── tools/           # ADK tools for agents
├── api/             # FastAPI routes and endpoints
├── utils/           # Utilities (logging, enums)
└── tests/           # Test suites
```

## Prerequisites

- Python 3.10 or higher
- Google API Key (for Google ADK/Gemini)
- pip or poetry for dependency management

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd AgenticAI
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Create a `.env` file from the template:

```bash
cp .env.template .env
```

Edit `.env` and add your Google API key:

```bash
GOOGLE_API_KEY=your_google_api_key_here
GOOGLE_PROJECT_ID=your_project_id_here  # Optional
```

### 5. Initialize Database

The database will be automatically created when you first run the application. The SQLite database file will be created at `data/tasks.db`.

## Usage

### Starting the API Server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

API documentation (Swagger UI): `http://localhost:8000/docs`

Alternative API docs (ReDoc): `http://localhost:8000/redoc`

### API Endpoints

#### Create Tasks

```bash
POST /api/v1/tasks/create
```

**Request Body:**
```json
{
  "parent_ticket": "TICKET-12345",
  "tasks": [
    {
      "task_name": "Initialize system",
      "operator": "SYSTEMIZE",
      "has_automation": true,
      "order": 1,
      "worknotes": "Setup initial configuration"
    },
    {
      "task_name": "Manual approval",
      "operator": "MANUAL",
      "has_automation": false,
      "order": 2,
      "worknotes": "Requires manager approval"
    },
    {
      "task_name": "Process batch 1",
      "operator": "PARALLELIZE",
      "has_automation": true,
      "order": 3
    }
  ]
}
```

#### Execute Workflow

```bash
POST /api/v1/workflows/execute
```

**Request Body:**
```json
{
  "parent_ticket": "TICKET-12345",
  "notification_endpoint": "https://your-system.com/webhook",
  "async_mode": true
}
```

#### Get Workflow Status

```bash
GET /api/v1/workflows/{parent_ticket}/status
```

#### Update Task Status (for MANUAL tasks)

```bash
POST /api/v1/tasks/{task_id}/status
```

**Request Body:**
```json
{
  "status": "completed",
  "worknotes": "Task completed successfully",
  "changed_by": "user@example.com"
}
```

## Task Operators

### SYSTEMIZE
- **Behavior**: Tasks that can be automated
- **has_automation = true**: Agent auto-transitions through status flow
- **has_automation = false**: Treated as MANUAL (sends notification, waits for external update)

### MANUAL
- **Behavior**: Tasks requiring human intervention
- Agent sends REST notification to external system
- Status cannot be auto-changed by agent
- External system must call the API to update status

### PARALLELIZE
- **Behavior**: Tasks that can run concurrently
- Multiple tasks with this operator execute simultaneously
- Each task processes independently via ParallelAgent
- No inter-task dependencies during execution

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black .
ruff check .
```

### Type Checking

```bash
mypy .
```

## Architecture

### Agent Hierarchy

```
MasterWorkflowAgent (SequentialAgent)
├── PreparationAgent (groups tasks by operator)
├── ParallelTasksCoordinator (ParallelAgent)
│   └── [Multiple ParallelizeTaskAgents]
├── SystemizeTasksLoop (LoopAgent)
│   └── SystemizeTaskAgent (processes one task per iteration)
└── ManualTasksSequence (SequentialAgent)
    └── [Multiple ManualNotifierAgents]
```

### Database Schema

- **parent_tickets**: Workflow sessions
- **tasks**: Individual work items
- **task_status_history**: Audit trail of status changes
- **notifications**: MANUAL task notifications

## Configuration

All configuration is managed through environment variables. Key settings:

- `DATABASE_URL`: SQLite database location
- `GOOGLE_API_KEY`: Google API key for ADK
- `ADK_MODEL`: Gemini model to use (default: gemini-2.0-flash-exp)
- `DEFAULT_NOTIFICATION_ENDPOINT`: Webhook URL for MANUAL task notifications
- `NOTIFICATION_TIMEOUT`: HTTP timeout for notifications (seconds)
- `NOTIFICATION_MAX_RETRIES`: Max retry attempts for failed notifications

## Automation Service

The `automation_service.py` is currently a stub implementation. To integrate with your actual automation infrastructure:

1. Edit `services/automation_service.py`
2. Implement API calls to your automation platform (Jenkins, GitLab CI, etc.)
3. Update the `check_automation()` method to query real job status

## Troubleshooting

### Database Issues

If you encounter database errors, delete the database file and restart:

```bash
rm data/tasks.db
```

### Google API Key Issues

Ensure your `GOOGLE_API_KEY` is valid and has access to Gemini models:

```bash
echo $GOOGLE_API_KEY
```

### Port Already in Use

Change the port in `.env`:

```bash
API_PORT=8001
```

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Support

For issues and questions, please open an issue on GitHub.