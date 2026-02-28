# AI Workflow Orchestrator

A production-grade, deterministic AI workflow execution engine built with Python, Flask, SQLAlchemy, and React.

## Core Concepts

The system is designed around correctness, safety, and evolution resilience. It uses a strict state machine to enforce workflow lifecycle semantics and a layered architecture to keep business logic isolated.

### Key Entities
- **Workflow**: The top-level definition (e.g., "Invoice Processor").
- **WorkflowVersion**: An immutable snapshot of a workflow's steps.
- **Step**: A single unit of work (AI, Validation, or Transform).
- **WorkflowRun**: An execution of a specific version.
- **StepRun**: The execution record of a single step within a run.

## Architecture & Design Decisions

### Layered Architecture
- **Domain Layer**: Pure logic. Defines invariants, state transitions, and custom exceptions. No database coupling.
- **Models/Schemas**: SQLAlchemy for persistence + DB constraints. Pydantic for strict API boundaries.
- **Services**: The orchestration layer. Coordinates between Domain rules and the DB.
- **API**: Thin Flask controllers. All they do is parse the request, call a service, and return JSON.

### Strict State Machine
The state lifecycle (`PENDING -> RUNNING -> COMPLETED | FAILED`) is explicitly defined in `domain/state_machine.py`. 
- State transitions are validated before being applied.
- `COMPLETED` and `FAILED` are terminal states. A run can never transition back from them.

### Transaction Boundaries
In `execution_service.py`, a `WorkflowRun` executes entirely within a single database transaction. 
- If all steps succeed, the final output and `COMPLETED` state are committed.
- If any step fails, the failure is caught, the run is marked `FAILED`, and *then* committed. This ensures we never leak partial state while preserving the failure logs for observability.

### AI Safety & Validation
- **Interface Segregation**: The `AIClient` is an abstract interface. The domain logic never touches an LLM directly.
- **Schema Validation**: Every step can define an `output_schema` (JSON Schema). The `ai/schema_validator.py` enforces this strictly. If an AI output violates the schema, the step fails.
- **Retry Policy**: Steps configure `max_retries`. If schema validation fails, the system automatically retries generation up to that limit before failing the run.

### Extensibility via Transform Registry
The `TRANSFORM` step type does not hardcode logic into the execution service. It uses `ai/transform_registry.py` to map string names to pure, deterministic Python functions. Adding a new transform requires zero changes to the core execution engine.

### Immutability & Safety Invariants
- **Published Versions**: Once `is_published=True`, a version's steps cannot be added, removed, or modified.
- **Execution Guard**: Only published versions can be executed.
- **Archived Workflows**: Archiving a workflow permanently blocks execution and new version creation.
- **Step Ordering**: The system enforces that step orders start at 1, are sequential (no gaps), and contain no duplicates.

## Getting Started

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -e ".[test]"

# Run tests
pytest app/tests/ -v

# Run server (default port 5000)
flask run
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` to view the application.

## Testing Strategy
The test suite (in `app/tests/`) bypasses the API layer to test the core services directly using an in-memory SQLite database and a `MockAIClient`. Tests explicitly verify:
1. State machine transition enforcement
2. Version immutability rules
3. Step ordering invariants
4. AI schema validation failures and retries
5. Transaction boundary rollback on failure propagation
6. Full end-to-end execution success
