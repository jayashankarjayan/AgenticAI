# System Architecture

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT                                   │
│              (HTTP Client, Browser, curl)                        │
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTP/JSON
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                     FASTAPI APPLICATION                          │
├─────────────────────────────────────────────────────────────────┤
│  Routes:                                                         │
│  • POST /api/v1/tasks/create                                     │
│  • GET  /api/v1/tasks/{parent_ticket}                            │
│  • POST /api/v1/tasks/{task_id}/status                           │
│  • POST /api/v1/workflows/execute                                │
│  • GET  /api/v1/workflows/{parent_ticket}/status                 │
│  • GET  /api/v1/sessions/{parent_ticket}                         │
│  • DELETE /api/v1/sessions/{parent_ticket}                       │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                   WORKFLOW ORCHESTRATOR                          │
│                  (Google ADK Multi-Agent)                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  MasterWorkflowAgent (SequentialAgent)                          │
│  ┌──────────────────────────────────────────────────────┐      │
│  │                                                       │      │
│  │  Phase 1: PreparationAgent                           │      │
│  │  ┌─────────────────────────────────────────┐        │      │
│  │  │ • Query database for all tasks          │        │      │
│  │  │ • Group by operator type                │        │      │
│  │  │ • Store in context.state                │        │      │
│  │  └─────────────────────────────────────────┘        │      │
│  │                                                       │      │
│  │  Phase 2: ParallelAgent (PARALLELIZE tasks)         │      │
│  │  ┌─────────────────────────────────────────┐        │      │
│  │  │  Sub-Agent 1  │  Sub-Agent 2  │  ...    │        │      │
│  │  │  ┌─────────┐  │  ┌─────────┐  │         │        │      │
│  │  │  │ Task A  │  │  │ Task B  │  │  (N)    │        │      │
│  │  │  └─────────┘  │  └─────────┘  │         │        │      │
│  │  │      ↓        │      ↓        │    ↓    │        │      │
│  │  │  update_task_status (concurrent)         │        │      │
│  │  └─────────────────────────────────────────┘        │      │
│  │                                                       │      │
│  │  Phase 3: LoopAgent (SYSTEMIZE tasks)               │      │
│  │  ┌─────────────────────────────────────────┐        │      │
│  │  │ Loop: For each SYSTEMIZE task           │        │      │
│  │  │  ┌──────────────────────────────┐       │        │      │
│  │  │  │ if has_automation:           │       │        │      │
│  │  │  │   • check_automation         │       │        │      │
│  │  │  │   • update_task_status       │       │        │      │
│  │  │  │ else:                        │       │        │      │
│  │  │  │   • send_notification        │       │        │      │
│  │  │  └──────────────────────────────┘       │        │      │
│  │  │ Until: All SYSTEMIZE tasks done         │        │      │
│  │  └─────────────────────────────────────────┘        │      │
│  │                                                       │      │
│  │  Phase 4: SequentialAgent (MANUAL tasks)            │      │
│  │  ┌─────────────────────────────────────────┐        │      │
│  │  │ For each MANUAL task (in order):        │        │      │
│  │  │  ┌──────────────────────────────┐       │        │      │
│  │  │  │ • update_task_status         │       │        │      │
│  │  │  │   (to in_progress)           │       │        │      │
│  │  │  │ • send_notification          │       │        │      │
│  │  │  │ • Wait for external update   │       │        │      │
│  │  │  └──────────────────────────────┘       │        │      │
│  │  └─────────────────────────────────────────┘        │      │
│  │                                                       │      │
│  └──────────────────────────────────────────────────────┘      │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                      ADK TOOLS                                   │
├─────────────────────────────────────────────────────────────────┤
│  • update_task_status(task_id, status, ...)                     │
│  • send_notification(task_id, endpoint, ...)                    │
│  • check_automation(task_id, task_name, ...)                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                      SERVICES LAYER                              │
├─────────────────────────────────────────────────────────────────┤
│  TaskService              SessionService                         │
│  • create_task            • get_or_create_parent_ticket          │
│  • get_task_by_id         • update_parent_ticket_status          │
│  • update_task_status     • delete_parent_ticket                 │
│  • get_workflow_progress                                         │
│                                                                  │
│  NotificationService      AutomationService                      │
│  • send_notification      • check_automation (stub)              │
│  • retry with backoff     • trigger_automation (stub)            │
│  • track attempts         • cancel_automation (stub)             │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                    SQLite DATABASE                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  parent_tickets                                                  │
│  ┌──────────────────────────────────────┐                       │
│  │ id | parent_ticket | session_id |    │                       │
│  │ status | created_at | updated_at |   │                       │
│  │ metadata                             │                       │
│  └──────────────────────────────────────┘                       │
│                 │                                                │
│                 │ 1:N                                            │
│                 ↓                                                │
│  tasks                                                           │
│  ┌──────────────────────────────────────┐                       │
│  │ id | parent_ticket | task_name |     │                       │
│  │ status | operator | has_automation | │                       │
│  │ order_index | worknotes | ... |      │                       │
│  └──────────────────────────────────────┘                       │
│                 │                                                │
│        ┌────────┴────────┐                                      │
│        │ 1:N             │ 1:N                                  │
│        ↓                 ↓                                       │
│  task_status_history   notifications                            │
│  ┌────────────────┐    ┌────────────────┐                      │
│  │ id | task_id | │    │ id | task_id | │                      │
│  │ from_status |  │    │ endpoint_url | │                      │
│  │ to_status |    │    │ status |       │                      │
│  │ changed_by |   │    │ attempts |     │                      │
│  │ changed_at |   │    │ payload |      │                      │
│  └────────────────┘    └────────────────┘                      │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Task Creation Flow

```
User/Client
    │
    │ POST /api/v1/tasks/create
    ↓
TasksRouter (api/routes/tasks.py)
    │
    ├──→ SessionService.get_or_create_parent_ticket()
    │        └──→ Database: INSERT parent_tickets
    │
    └──→ TaskService.create_task() (for each task)
             └──→ Database: INSERT tasks, task_status_history
```

### 2. Workflow Execution Flow

```
User/Client
    │
    │ POST /api/v1/workflows/execute
    ↓
WorkflowsRouter (api/routes/workflows.py)
    │
    ↓
WorkflowOrchestrator
    │
    ├──→ prepare_tasks()
    │    └──→ TaskService.get_tasks_by_parent_ticket()
    │         └──→ Database: SELECT tasks
    │
    ├──→ create_workflow_agent()
    │    └──→ MasterWorkflowAgent (SequentialAgent)
    │
    └──→ execute()
         │
         ├──→ Phase 1: PARALLELIZE
         │    └──→ ParallelAgent
         │         └──→ Multiple ParallelizeTaskAgents
         │              └──→ Tools: update_task_status
         │
         ├──→ Phase 2: SYSTEMIZE
         │    └──→ LoopAgent
         │         └──→ SystemizeTaskAgent (each iteration)
         │              └──→ Tools: check_automation, update_task_status
         │
         └──→ Phase 3: MANUAL
              └──→ SequentialAgent
                   └──→ ManualNotifierAgent (each task)
                        └──→ Tools: update_task_status, send_notification
```

### 3. Status Update Flow (MANUAL tasks)

```
External System
    │
    │ POST /api/v1/tasks/{task_id}/status
    ↓
TasksRouter (api/routes/tasks.py)
    │
    ↓
TaskService.update_task_status()
    │
    ├──→ Validate transition (to_do → in_progress → completed)
    │
    ├──→ Database: UPDATE tasks
    │
    └──→ Database: INSERT task_status_history
```

## State Management

### ADK Session State

```python
context.state = {
    "parent_ticket": "TICKET-12345",
    "tasks_by_operator": {
        "PARALLELIZE": [task1_dict, task2_dict],
        "SYSTEMIZE": [task3_dict, task4_dict],
        "MANUAL": [task5_dict, task6_dict]
    },
    "current_phase": "parallelize|systemize|manual|completed",
    "completed_tasks": [],
    "failed_tasks": [],
    "notification_endpoint": "https://external-system.com/webhook"
}
```

### Task State Transitions

```
┌─────────┐
│  to_do  │
└────┬────┘
     │ Agent: update_task_status(in_progress)
     ↓
┌─────────────┐
│ in_progress │
└──────┬──────┘
       │
       │ SYSTEMIZE (has_automation): Agent completes
       │ MANUAL: External system completes
       │ PARALLELIZE: Agent completes
       │
       ↓
┌───────────┐
│ completed │
└───────────┘
```

## Security Considerations

1. **API Authentication**: Add JWT/OAuth (not implemented)
2. **Database**: Use connection pooling and WAL mode
3. **Notifications**: Validate endpoint URLs
4. **Input Validation**: Pydantic schemas validate all inputs
5. **SQL Injection**: Protected by SQLAlchemy ORM
6. **Rate Limiting**: Add rate limiting middleware (not implemented)

## Scalability

### Current (SQLite)
- Single instance
- Suitable for: Development, small deployments
- Limitation: ~1000 tasks/min

### Production (PostgreSQL)
- Multiple instances with load balancer
- Async connection pooling
- Database replication
- Suitable for: Enterprise scale
- Capacity: 10,000+ tasks/min

## Monitoring Points

1. **API Metrics**: Request count, latency, errors
2. **Agent Execution**: Success rate, duration, failures
3. **Database**: Query performance, connection pool
4. **Notifications**: Delivery rate, retry count
5. **Task Progress**: Completion rate, bottlenecks
