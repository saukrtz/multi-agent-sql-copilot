# 🤖 Multi-Agent SQL Pipeline - Lab 5

## CrewAI-Based Collaborative SQL Generation & Execution System

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://www.python.org/)
[![CrewAI](https://img.shields.io/badge/CrewAI-0.28%2B-green)](https://crewai.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Table of Contents

1. [Project Overview](#-project-overview)
2. [Architecture](#-architecture)
3. [Key Features](#-key-features)
4. [Quick Start](#-quick-start)
5. [Installation](#-installation)
6. [Usage](#-usage)
7. [Agent Details](#-agent-details)
8. [Data Engineering Concepts](#-data-engineering-concepts)
9. [API Reference](#-api-reference)
10. [Testing](#-testing)
11. [Monitoring & Observability](#-monitoring--observability)
12. [Security](#-security)
13. [Future Improvements](#-future-improvements)
14. [Contributing](#-contributing)

---

## 🎯 Project Overview

This project implements a **production-grade multi-agent system** using **CrewAI** framework that enables collaborative SQL query generation and execution. The system transforms natural language queries into optimized, validated, and governed SQL statements through a pipeline of specialized AI agents.

### Business Problem Statement

Data analysts and business users often struggle with:
- Writing complex SQL queries
- Understanding database schemas
- Ensuring query performance and security
- Adhering to data governance policies

### Solution

This system provides an **intelligent abstraction layer** where users express intent in natural language, and a team of specialized agents collaboratively:
1. **Generates** appropriate SQL
2. **Reviews** for optimization and best practices
3. **Validates** schema compliance
4. **Enforces** governance policies
5. **Executes** safely and returns formatted results

### Target Users

- **Data Analysts** - Natural language to insights
- **Business Users** - Self-service data access
- **Data Engineers** - Automated query optimization
- **Governance Teams** - Policy enforcement

---

## 🏗️ Architecture

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                               │
│              (CLI / Interactive / API / Notebook)                   │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      ORCHESTRATION LAYER                             │
│                    MultiAgentSQLPipeline                           │
│         ┌──────────────────────────────────────────┐               │
│         │         CREWAI TASK MANAGER              │               │
│         │    (Sequential Process with Feedback)    │               │
│         └──────────────────────────────────────────┘               │
└─────────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   GENERATOR     │ │    REVIEWER     │ │    EXECUTOR     │
│     AGENT       │ │     AGENT       │ │     AGENT       │
│                 │ │                 │ │                 │
│ • NL → SQL      │ │ • Optimization  │ │ • Safe Execute  │
│ • Schema Aware  │ │ • Security Check│ │ • Format Results│
│ • Join Logic    │ │ • Best Practices│ │ • Error Handle  │
└────────┬────────┘ └────────┬────────┘ └────────┬────────┘
         │                     │                     │
         │         ┌──────────┴──────────┐         │
         │         │                       │         │
         ▼         ▼                       ▼         ▼
┌──────────────────────────────────────────────────────────────┐
│                    EXTENSION AGENTS                           │
│              (Lab 5 Exercise Implementation)                   │
│                                                               │
│  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐     │
│  │   VALIDATION  │ │   GOVERNANCE  │ │    RETRY      │     │
│  │     AGENT     │ │     AGENT     │ │   MECHANISM   │     │
│  │               │ │               │ │               │     │
│  │ • Schema Drift│ │ • PII Detect  │ │ • Exponential │     │
│  │ • Type Check  │ │ • Cost Est.   │ │   Backoff     │     │
│  │ • Constraint  │ │ • Access Ctrl │ │ • Circuit Brk │     │
│  └───────────────┘ └───────────────┘ └───────────────┘     │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      INFRASTRUCTURE LAYER                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────┐    ┌─────────────────┐    ┌──────────────┐  │
│  │   GROQ API      │    │    SQLITE       │    │   LOGGING    │  │
│  │ (Llama 3.1 8B)  │    │   DATABASE      │    │  & METRICS   │  │
│  │                 │    │                 │    │              │  │
│  │ • SQL Gen       │    │ • Schema        │    │ • Structured │  │
│  │ • Optimization  │    │ • Sample Data   │    │ • JSON Logs  │  │
│  │ • NLP           │    │ • Indexes       │    │ • Metrics    │  │
│  └─────────────────┘    └─────────────────┘    └──────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

### Data Flow Architecture

```
┌────────────┐     ┌────────────┐     ┌────────────┐     ┌────────────┐
│   BRONZE   │ ──→ │   SILVER   │ ──→ │    GOLD    │ ──→ │  OUTPUT    │
│            │     │            │     │            │     │            │
│ Raw User   │     │ Generated  │     │ Validated  │     │ Executed   │
│ Query      │     │ SQL        │     │ Optimized  │     │ Results    │
│            │     │            │     │ SQL        │     │            │
└────────────┘     └────────────┘     └────────────┘     └────────────┘
      │                   │                   │                   │
      ▼                   ▼                   ▼                   ▼
  [Generator]        [Reviewer]       [Validator]         [Executor]
  Agent              Agent              +Governance         Agent
```

---

## ✨ Key Features

### 🔧 Core Capabilities

| Feature | Description | Implementation |
|---------|-------------|----------------|
| **Natural Language to SQL** | Convert plain English to SQL | Grok API + Llama 3.1 8B |
| **Multi-Agent Collaboration** | 5 specialized agents working together | CrewAI Framework |
| **Schema Awareness** | Understands table relationships | Dynamic introspection |
| **Query Optimization** | Automated performance review | Pattern detection + LLM |
| **Safety Controls** | Read-only execution, validation | SQLite + governance layer |
| **PII Detection** | Detects sensitive data exposure | Regex patterns + governance |
| **Cost Estimation** | Query cost prediction | Heuristic analysis |
| **Retry Mechanism** | Resilient execution | Tenacity + exponential backoff |

### 🛡️ Security Features

- ✅ **Read-only mode** by default
- ✅ **PII pattern detection** (email, SSN, phone, etc.)
- ✅ **SQL injection prevention**
- ✅ **Access control by user role**
- ✅ **Dangerous query blocking** (DROP, TRUNCATE)
- ✅ **Audit logging** of all queries

### 📊 Observability

- Structured JSON logging
- Agent-level metrics (success rate, latency)
- Query execution audit trail
- Pipeline performance tracking

---

## 🚀 Quick Start

### Prerequisites

```bash
# Python 3.9 or higher
python --version

# Virtual environment at:
# /Users/as-mac-1224/Documents/genai/data_pipeline/.venv
```

### 1. Clone and Setup

```bash
# Navigate to project
cd /Users/as-mac-1224/Documents/genai/data_pipeline/gen_ai/day11/lab5

# Activate virtual environment
source /Users/as-mac-1224/Documents/genai/data_pipeline/.venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Key

The system uses the existing Grok API key from `day5/.env`:

```bash
# Ensure day5/.env exists with:
# GROQ_API_KEY=your_api_key_here
# GROQ_BASE_URL=https://api.x.ai/v1
```

### 3. Run Interactive Demo

```bash
# Interactive mode (recommended for testing)
python run.py --interactive

# Or single query
python run.py --query "Show total sales by region"
```

---

## 📦 Installation

### Dependencies

```txt
crewai>=0.28.0
grok>=0.6.0
requests>=2.31.0
sqlalchemy>=2.0.0
pandas>=2.0.0
python-dotenv>=1.0.0
tenacity>=8.2.0
```

### Virtual Environment

```bash
# Using existing venv
source /Users/as-mac-1224/Documents/genai/data_pipeline/.venv/bin/activate

# Install all packages
pip install -r requirements.txt
```

### Database Initialization

```bash
# Initialize with sample data
python run.py --init-db

# Or programmatically
from database import init_database
init_database()
```

---

## 🎮 Usage

### Interactive Mode

```bash
python run.py --interactive
```

Example session:
```
🎯 Interactive Mode - Enter natural language queries
Type 'quit', 'exit', or press Ctrl+C to exit
======================================================================

> Show total sales by region

⏳ Processing...

======================================================================
RESULT SUMMARY
======================================================================
✅ Status: SUCCESS

📝 Original Query: Show total sales by region

🔍 Final SQL:
```sql
SELECT r.region_name, SUM(s.total_amount) as total_revenue
FROM sales s
JOIN regions r ON s.region_id = r.region_id
GROUP BY r.region_name
ORDER BY total_revenue DESC
```

📊 Execution Results:
   - Rows returned: 3
   - Execution time: 12.45ms

📋 Output:
  region_name      total_revenue
 North America         5215.0
 Europe                3979.0
 Asia Pacific          4240.0

⏱️  Total Pipeline Time: 2847.32ms
🤖 Agents Involved: generator, reviewer, executor, validator, governance

======================================================================
```

### Single Query Execution

```bash
# Default table output
python run.py --query "Top 5 products by sales"

# JSON output
python run.py --query "Employee count by department" --output json

# Markdown format
python run.py --query "Sales summary" --format markdown

# CSV format with max 10 rows
python run.py --query "All employees" --format csv --max-rows 10

# With retries
python run.py --query "Complex analysis" --retry 3

# Verbose logging
python run.py --query "Debug test" --verbose
```

### Programmatic Usage

```python
from pipeline import MultiAgentSQLPipeline
from database import init_database

# Initialize database
init_database()

# Create pipeline
pipeline = MultiAgentSQLPipeline(enable_all_agents=True)

# Execute query
result = pipeline.execute(
    user_query="Show total sales by region",
    output_format="table"
)

# Access results
if result.success:
    print(f"SQL: {result.final_sql}")
    print(f"Rows: {result.execution_result['row_count']}")
    print(f"Output: {result.execution_result['formatted_output']}")
else:
    print(f"Error: {result.error}")

# Get metrics
metrics = pipeline.get_agent_metrics()
print(f"Generator success rate: {metrics['generator']['success_rate']}")
```

### Standalone Functions

```python
from pipeline import run_pipeline, run_with_retry

# Simple execution
result = run_pipeline("Show employees in Sales department")

# With retry
result = run_with_retry(
    "Complex query",
    max_retries=3,
    output_format="json"
)
```

---

## 🤖 Agent Details

### 1. SQL Generator Agent

**Purpose**: Converts natural language to SQL

**Capabilities**:
- Schema-aware query generation
- JOIN detection and optimization
- Aggregation and window function support
- Parameterized query generation

**Implementation**: `agents/generator_agent.py`

**Example**:
```python
from agents.generator_agent import generate_sql

result = generate_sql("Show total sales by region")
# Returns: {"sql": "SELECT ...", "explanation": "..."}
```

### 2. SQL Reviewer Agent

**Purpose**: Reviews and optimizes SQL queries

**Checks**:
- Performance optimization
- Anti-pattern detection (SELECT *, implicit JOINs)
- Security vulnerability scanning
- Best practices validation

**Implementation**: `agents/reviewer_agent.py`

### 3. SQL Executor Agent

**Purpose**: Safe SQL execution with formatting

**Features**:
- Read-only enforcement
- Multiple output formats (JSON, CSV, Table, Markdown)
- Error handling and recovery
- Execution metrics tracking

**Implementation**: `agents/executor_agent.py`

### 4. SQL Validation Agent

**Purpose**: Schema compliance checking

**Validations**:
- Table existence verification
- Column name validation
- Data type compatibility
- Foreign key relationship checks
- Schema drift detection

**Implementation**: `agents/validation_agent.py`

### 5. Governance Agent

**Purpose**: Policy enforcement and compliance

**Checks**:
- PII detection (email, SSN, phone, etc.)
- Query cost estimation
- Access control validation
- Security pattern detection
- Compliance rule enforcement

**Implementation**: `agents/governance_agent.py`

---

## 📚 Data Engineering Concepts

### Bronze-Silver-Gold Architecture

Applied to query transformation pipeline:

| Layer | Data State | Processing |
|-------|-----------|------------|
| **Bronze** | Raw user query | Initial parsing |
| **Silver** | Generated SQL | Review, optimization |
| **Gold** | Validated SQL | Governance approved |

### Design Patterns

1. **ReAct Pattern**: Reasoning + Acting in agents
2. **Chain-of-Thought**: Step-by-step SQL generation
3. **Multi-Agent Collaboration**: Specialized agents working together
4. **Circuit Breaker**: Fail-fast on repeated errors

### Error Handling Strategy

```
Error Detection → Classification → Recovery Action
      ↓                ↓               ↓
   Syntax Error    Transient      Retry with
   Schema Error    Permanent      backoff
   API Error       Unknown        Escalate
```

### Retry Mechanism

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((GrokAPIError, RequestException))
)
def generate_with_retry():
    return grok_client.generate(...)
```

### Database Design

**Schema**: Star schema with sales fact table

```sql
-- Dimensions
regions (region_id, region_name, country)
departments (dept_id, dept_name, region_id, budget)
employees (employee_id, name, dept_id, salary)
products (product_id, name, category, price)

-- Fact Table
sales (sale_id, date, employee_id, product_id, quantity, amount)
```

**Indexes**: Optimized for analytical queries

```sql
CREATE INDEX idx_sales_date ON sales(sale_date);
CREATE INDEX idx_sales_region ON sales(region_id);
CREATE INDEX idx_sales_employee ON sales(employee_id);
```

---

## 📖 API Reference

### Pipeline Classes

#### `MultiAgentSQLPipeline`

```python
pipeline = MultiAgentSQLPipeline(enable_all_agents=True)

# Execute with full options
result = pipeline.execute(
    user_query=str,           # Natural language query
    output_format="json",     # json, csv, table, markdown
    max_rows=1000,            # Result limit
    user_role="analyst"       # Role for governance
)

# Execute with retry
result = pipeline.execute_with_retry(
    user_query=str,
    max_retries=3,
    **kwargs
)

# Get metrics
metrics = pipeline.get_agent_metrics()
```

#### `PipelineResult`

```python
result = PipelineResult(
    success=bool,
    user_query=str,
    generated_sql=str,
    reviewed_sql=str,
    final_sql=str,
    execution_result=dict,
    error=str,
    execution_time_ms=float,
    agents_involved=list,
    metadata=dict
)
```

### Database Module

```python
from database import get_database, init_database

# Initialize schema and data
init_database()

# Get manager
db = get_database()

# Get schema for LLM context
schema = db.get_schema_context()

# Execute query safely
result = db.execute_query("SELECT * FROM sales")
# Returns: {"success": bool, "rows": [], "columns": [], "row_count": int}

# Validate query
is_valid, message = db.validate_query("SELECT * FROM sales")
```

### Grok Client

```python
from grok_client import get_grok_client

client = get_grok_client()

# Generate SQL
result = client.generate_sql(
    natural_query="Show sales by region",
    schema_context=schema,
    history=[]
)

# Review SQL
result = client.review_sql(
    sql_query="SELECT * FROM sales",
    schema_context=schema,
    query_intent="Show all sales"
)
```

---

## 🧪 Testing

### Unit Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific module
pytest tests/test_agents.py -v

# With coverage
pytest --cov=agents --cov=pipeline
```

### Integration Tests

```bash
# Test full pipeline
python run.py --query "Test query" --verbose

# Test individual agents
python agents/generator_agent.py
python agents/reviewer_agent.py
python agents/executor_agent.py
```

### Test Data

Sample e-commerce database with:
- 4 regions
- 5 departments
- 7 employees
- 7 products
- 15 sales transactions

---

## 📊 Monitoring & Observability

### Logging

```python
# Structured JSON logging
{
    "timestamp": "2026-05-11T12:45:30",
    "agent": "SQLGenerator",
    "level": "INFO",
    "message": "Generated SQL",
    "metadata": {
        "query": "Show sales...",
        "sql_length": 124,
        "latency_ms": 1450
    }
}
```

### Metrics

```python
# Agent metrics
{
    "generator": {
        "total_calls": 10,
        "successful_calls": 9,
        "failed_calls": 1,
        "success_rate": "90.0%"
    }
}
```

### Performance Monitoring

Track:
- End-to-end pipeline latency
- Agent execution time
- Database query time
- API response time
- Retry counts

---

## 🔒 Security

### Security Checklist

- ✅ API keys stored in `.env` (not in repo)
- ✅ `.gitignore` excludes all secrets
- ✅ Read-only database mode by default
- ✅ SQL injection pattern detection
- ✅ PII detection and alerting
- ✅ Query validation before execution
- ✅ Role-based access control
- ✅ Dangerous query blocking

### PII Detection Patterns

```python
PII_PATTERNS = {
    "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
    "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
    "phone": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
    "credit_card": r'\b(?:\d[ -]*?){13,16}\b',
}
```

---

## 🔮 Future Improvements

### Short-term

1. **LangGraph Integration**: Complex stateful workflows
2. **Vector Store**: Query embedding for semantic search
3. **Streaming**: Real-time result streaming
4. **Caching**: Redis-based query cache

### Medium-term

1. **Multi-database Support**: PostgreSQL, MySQL, Snowflake
2. **Query Explanation**: Natural language explanation of SQL
3. **Visualization**: Auto-generated charts and dashboards
4. **Feedback Loop**: Learn from user corrections

### Long-term

1. **Autonomous Optimization**: Self-improving query generation
2. **Multi-modal**: Support for image/audio queries
3. **Federation**: Cross-database query support
4. **Governance Dashboard**: Web UI for policy management

---

## 🤝 Contributing

### Development Setup

```bash
# Clone repository
git clone <repo-url>
cd day11/lab5

# Install dev dependencies
pip install -r requirements.txt

# Run tests
pytest

# Code formatting
black agents/ pipeline.py
isort agents/ pipeline.py

# Type checking
mypy agents/ --ignore-missing-imports
```

### Commit Convention

```
feat: Add new agent capability
fix: Resolve SQL generation bug
docs: Update README with examples
refactor: Optimize agent orchestration
test: Add integration tests
```

---

## 📄 License

MIT License - See LICENSE file for details

---

## 🙏 Acknowledgments

- **CrewAI Framework** - Multi-agent orchestration
- **Grok API** - Llama 3.1 8B model access
- **SIG-GENAI Program** - Course materials and lab structure

---

## 📞 Contact

For questions or issues:
- Create an issue in the repository
- Check the `archive.md` for detailed implementation logs

---

**Last Updated**: May 11, 2026  
**Version**: 1.0.0  
**Author**: Multi-Agent SQL Pipeline Team
