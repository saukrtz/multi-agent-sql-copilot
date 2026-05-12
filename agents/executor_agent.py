#!/usr/bin/env python3
"""
SQL Executor Agent - Lab 5 Multi-Agent SQL Pipeline
Executes validated SQL queries with safety controls and result formatting
"""

import json
import logging
import time
from typing import Dict, Any, Optional, List
try:
    from crewai import Agent, Task, LLM
except ImportError:
    from crewai_stub import Agent, Task, LLM
import pandas as pd

from .base_agent import BaseAgent, AgentResult
from database import get_database


logger = logging.getLogger(__name__)


class SQLExecutorAgent(BaseAgent):
    """
    Agent responsible for safe execution of SQL queries
    
    Responsibilities:
    - Execute validated SQL against database
    - Enforce read-only mode (if configured)
    - Format results (JSON, CSV, table)
    - Handle execution errors gracefully
    - Track execution metrics
    """
    
    def __init__(self):
        super().__init__(
            name="SQLExecutor",
            role="SQL Execution Agent",
            goal="Safely execute SQL queries and return formatted results"
        )
        self.db = get_database()
    
    def execute(self, context: Dict[str, Any]) -> AgentResult:
        """
        Execute SQL query
        
        Context expected keys:
        - reviewed_sql: SQL to execute (from reviewer agent)
        - output_format: Optional - json, csv, table, markdown (default: json)
        - max_rows: Optional - limit rows returned
        """
        self._log_execution(context)
        
        try:
            sql = context.get("reviewed_sql") or context.get("generated_sql")
            output_format = context.get("output_format", "json")
            max_rows = context.get("max_rows", 1000)
            
            if not sql:
                return self.create_failure_result("No SQL provided for execution")
            
            # Validate query before execution
            is_valid, message = self.db.validate_query(sql)
            if not is_valid:
                return self.create_failure_result(f"Query validation failed: {message}")
            
            # Execute with timing
            start_time = time.time()
            
            self.logger.info(f"Executing SQL: {sql[:80]}...")
            
            exec_result = self.db.execute_query(sql)
            
            execution_time = time.time() - start_time
            
            if not exec_result["success"]:
                return self.create_failure_result(
                    f"Execution failed: {exec_result['error']}",
                    {"sql": sql, "error_details": exec_result.get("error")}
                )
            
            # Format results
            formatted_output = self._format_results(
                exec_result["rows"],
                exec_result["columns"],
                output_format,
                max_rows
            )
            
            result_data = {
                "sql": sql,
                "success": True,
                "row_count": exec_result["row_count"],
                "columns": exec_result["columns"],
                "results": exec_result["rows"][:max_rows],
                "formatted_output": formatted_output,
                "execution_time_ms": round(execution_time * 1000, 2),
                "output_format": output_format,
                "truncated": exec_result["row_count"] > max_rows
            }
            
            self.logger.info(
                f"Execution complete - {exec_result['row_count']} rows "
                f"in {execution_time:.3f}s"
            )
            
            return self.create_success_result(
                data=result_data,
                metadata={
                    "agent_type": "executor",
                    "rows_returned": exec_result["row_count"],
                    "execution_time_ms": round(execution_time * 1000, 2)
                }
            )
            
        except Exception as e:
            self.logger.exception("SQL execution failed")
            return self.create_failure_result(f"Execution error: {str(e)}")
    
    def _format_results(
        self,
        rows: List[Dict],
        columns: List[str],
        format_type: str,
        max_rows: int
    ) -> str:
        """Format results according to output type"""
        
        # Limit rows
        rows = rows[:max_rows]
        
        if format_type == "json":
            return json.dumps(rows, indent=2, default=str)
        
        elif format_type == "csv":
            import io
            import csv
            
            output = io.StringIO()
            if columns and rows:
                writer = csv.DictWriter(output, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)
            return output.getvalue()
        
        elif format_type == "table":
            if not rows:
                return "No results"
            
            df = pd.DataFrame(rows)
            return df.to_string(index=False)
        
        elif format_type == "markdown":
            if not rows:
                return "No results"
            
            # Build markdown table
            lines = []
            
            # Header
            if columns:
                lines.append("| " + " | ".join(columns) + " |")
                lines.append("|" + "|".join([" --- " for _ in columns]) + "|")
            
            # Rows
            for row in rows:
                values = [str(row.get(col, "")) for col in columns]
                lines.append("| " + " | ".join(values) + " |")
            
            return "\n".join(lines)
        
        else:
            return json.dumps(rows, indent=2, default=str)
    
    def execute_batch(
        self,
        queries: List[Dict[str, Any]]
    ) -> List[AgentResult]:
        """
        Execute multiple queries in batch
        
        Args:
            queries: List of query context dictionaries
            
        Returns:
            List of AgentResults
        """
        results = []
        
        for i, query_context in enumerate(queries):
            self.logger.info(f"Executing batch query {i+1}/{len(queries)}")
            result = self.execute(query_context)
            results.append(result)
        
        return results


def create_executor_agent() -> Agent:
    """
    Create CrewAI Agent instance for SQL execution
    
    Returns:
        CrewAI Agent configured for SQL execution
    """
    return Agent(
        role="SQL Execution Agent",
        goal="Safely execute SQL queries and return formatted results",
        backstory="""You are a reliable database execution specialist. You ensure that
SQL queries run safely, efficiently, and return accurate results. You are meticulous
about error handling and always provide clear, well-formatted output. You respect
security policies and never execute unauthorized queries.""",
        verbose=True,
        allow_delegation=False,
        llm=LLM(
            model="grok/grok-2-1212",
            temperature=0.1
        )
    )


# Standalone function
def execute_sql(
    sql: str,
    output_format: str = "json",
    max_rows: int = 1000
) -> Dict[str, Any]:
    """
    Standalone function for SQL execution
    
    Args:
        sql: SQL query to execute
        output_format: Output format (json, csv, table, markdown)
        max_rows: Maximum rows to return
        
    Returns:
        Execution result with data and metadata
    """
    agent = SQLExecutorAgent()
    context = {
        "reviewed_sql": sql,
        "output_format": output_format,
        "max_rows": max_rows
    }
    
    result = agent.execute(context)
    
    return {
        "success": result.success,
        "data": result.data if result.success else None,
        "error": result.error
    }


if __name__ == "__main__":
    # Test the executor
    from database import init_database
    
    # Initialize database
    init_database()
    
    # Test queries
    test_queries = [
        "SELECT r.region_name, SUM(s.total_amount) as revenue FROM sales s JOIN regions r ON s.region_id = r.region_id GROUP BY r.region_name",
        "SELECT * FROM employees WHERE salary > 70000",
        "SELECT p.product_name, p.stock_quantity FROM products p WHERE p.stock_quantity < 50"
    ]
    
    for sql in test_queries:
        print(f"\n{'='*60}")
        print(f"SQL: {sql[:60]}...")
        print('='*60)
        
        result = execute_sql(sql, output_format="table", max_rows=5)
        
        if result["success"]:
            print(f"Row count: {result['data']['row_count']}")
            print(f"Execution time: {result['data']['execution_time_ms']}ms")
            print("\nResults:")
            print(result['data']['formatted_output'])
        else:
            print(f"Error: {result['error']}")
