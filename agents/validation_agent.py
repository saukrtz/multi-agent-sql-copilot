#!/usr/bin/env python3
"""
SQL Validation Agent - Lab 5 Multi-Agent SQL Pipeline
Validates SQL queries for schema correctness and syntax
"""

import logging
import re
import sqlite3
from typing import Dict, Any, List, Optional, Tuple
try:
    from crewai import Agent, Task, LLM
except ImportError:
    from crewai_stub import Agent, Task, LLM

from .base_agent import BaseAgent, AgentResult
from database import get_database


logger = logging.getLogger(__name__)


class SQLValidationAgent(BaseAgent):
    """
    Agent responsible for schema validation and syntax checking
    
    Responsibilities:
    - Validate table and column names exist in schema
    - Check data type compatibility
    - Detect schema drift
    - Validate SQL syntax
    - Check constraint compliance
    """
    
    def __init__(self):
        super().__init__(
            name="SQLValidator",
            role="SQL Validation Agent",
            goal="Validate SQL queries against database schema"
        )
        self.db = get_database()
    
    def execute(self, context: Dict[str, Any]) -> AgentResult:
        """
        Validate SQL against schema
        
        Context expected keys:
        - sql: SQL to validate
        - schema_context: Database schema information (optional)
        """
        self._log_execution(context)
        
        try:
            sql = context.get("sql") or context.get("reviewed_sql") or context.get("generated_sql")
            
            if not sql:
                return self.create_failure_result("No SQL provided for validation")
            
            self.logger.info(f"Validating SQL: {sql[:80]}...")
            
            # Run validation checks
            syntax_valid, syntax_error = self._validate_syntax(sql)
            if not syntax_valid:
                return self.create_failure_result(f"Syntax error: {syntax_error}")
            
            schema_valid, schema_issues = self._validate_schema_compliance(sql)
            
            # Compile validation results
            is_valid = syntax_valid and schema_valid
            
            result_data = {
                "sql": sql,
                "is_valid": is_valid,
                "syntax_valid": syntax_valid,
                "schema_compliant": schema_valid,
                "schema_issues": schema_issues,
                "syntax_error": syntax_error if not syntax_valid else None,
                "tables_referenced": self._extract_table_references(sql),
                "columns_referenced": self._extract_column_references(sql)
            }
            
            self.logger.info(f"Validation complete - Valid: {is_valid}")
            
            if is_valid:
                return self.create_success_result(
                    data=result_data,
                    metadata={"agent_type": "validator", "checks_passed": True}
                )
            else:
                return self.create_failure_result(
                    f"Validation failed: {', '.join(schema_issues)}",
                    result_data
                )
            
        except Exception as e:
            self.logger.exception("SQL validation failed")
            return self.create_failure_result(f"Validation error: {str(e)}")
    
    def _validate_syntax(self, sql: str) -> Tuple[bool, Optional[str]]:
        """
        Validate SQL syntax using SQLite EXPLAIN
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                # EXPLAIN will parse but not execute
                cursor.execute(f"EXPLAIN {sql}")
                return True, None
                
        except sqlite3.Error as e:
            return False, str(e)
        except Exception as e:
            return False, f"Unexpected error: {str(e)}"
    
    def _validate_schema_compliance(self, sql: str) -> Tuple[bool, List[str]]:
        """
        Check if referenced tables and columns exist
        
        Returns:
            Tuple of (is_compliant, list_of_issues)
        """
        issues = []
        
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get all tables in database
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                existing_tables = {row[0].lower() for row in cursor.fetchall()}
                
                # Extract table references from SQL
                table_refs = self._extract_table_references(sql)
                
                # Check each referenced table
                for table in table_refs:
                    if table.lower() not in existing_tables:
                        # Might be an alias - skip if it's a common alias pattern
                        if table.lower() in ['a', 'b', 'c', 's', 'e', 'p', 't']:
                            continue
                        issues.append(f"Table '{table}' does not exist in schema")
                
                # For each referenced table, check columns
                for table in table_refs:
                    if table.lower() in existing_tables:
                        cursor.execute(f"PRAGMA table_info({table})")
                        existing_cols = {col[1].lower() for col in cursor.fetchall()}
                        
                        # Get columns referenced for this table
                        cols = self._extract_columns_for_table(sql, table)
                        for col in cols:
                            if col != '*' and col.lower() not in existing_cols:
                                issues.append(f"Column '{col}' does not exist in table '{table}'")
                
                return len(issues) == 0, issues
                
        except Exception as e:
            return False, [f"Schema validation error: {str(e)}"]
    
    def _extract_table_references(self, sql: str) -> List[str]:
        """Extract table names referenced in SQL"""
        tables = set()
        
        # Pattern for FROM and JOIN
        patterns = [
            r'FROM\s+(\w+)',
            r'JOIN\s+(\w+)',
            r'INTO\s+(\w+)',
            r'UPDATE\s+(\w+)',
            r'TABLE\s+(\w+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, sql, re.IGNORECASE)
            tables.update(matches)
        
        return list(tables)
    
    def _extract_column_references(self, sql: str) -> List[str]:
        """Extract column names referenced in SQL"""
        cols = set()
        
        # Pattern for column references (simple approach)
        # Look for patterns like table.column or column in SELECT, WHERE, etc.
        patterns = [
            r'SELECT\s+(.*?)\s+FROM',
            r'WHERE\s+(.*?)(?:ORDER|GROUP|LIMIT|$)',
            r'ORDER\s+BY\s+([^,\s]+)',
            r'GROUP\s+BY\s+([^,\s]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, sql, re.IGNORECASE | re.DOTALL)
            for match in matches:
                # Extract individual column names
                col_matches = re.findall(r'\b(\w+)(?:\.\w+)?\b', match)
                cols.update(col_matches)
        
        return list(cols)
    
    def _extract_columns_for_table(self, sql: str, table: str) -> List[str]:
        """Extract columns referenced for a specific table"""
        # This is a simplified implementation
        cols = []
        
        # Look for table.column pattern
        pattern = rf'{table}\.(\w+)'
        cols = re.findall(pattern, sql, re.IGNORECASE)
        
        return cols
    
    def detect_schema_drift(self) -> Dict[str, Any]:
        """
        Detect differences between expected and actual schema
        
        Returns:
            Dictionary with drift detection results
        """
        drift_info = {
            "drift_detected": False,
            "new_tables": [],
            "removed_tables": [],
            "modified_tables": []
        }
        
        # This would compare against a schema registry
        # For now, just return current schema snapshot
        drift_info["current_schema"] = self.db.get_schema_context()
        
        return drift_info


def create_validation_agent() -> Agent:
    """
    Create CrewAI Agent instance for SQL validation
    
    Returns:
        CrewAI Agent configured for schema validation
    """
    return Agent(
        role="SQL Validation Agent",
        goal="Validate SQL queries against database schema",
        backstory="""You are a meticulous database schema specialist. You ensure that
all SQL queries reference valid tables and columns. You detect schema drift, validate
data types, and enforce schema compliance. You prevent runtime errors by catching
schema issues before execution.""",
        verbose=True,
        allow_delegation=False,
        llm=LLM(
            model="grok/grok-2-1212",
            temperature=0.1
        )
    )


# Standalone function
def validate_sql(sql: str) -> Dict[str, Any]:
    """
    Standalone function for SQL validation
    
    Args:
        sql: SQL to validate
        
    Returns:
        Validation result
    """
    agent = SQLValidationAgent()
    context = {"sql": sql}
    
    result = agent.execute(context)
    
    return {
        "valid": result.success,
        "issues": result.data.get("schema_issues", []) if result.data else [],
        "error": result.error
    }


if __name__ == "__main__":
    # Test the validator
    from database import init_database
    
    # Initialize database
    init_database()
    
    # Test queries
    test_cases = [
        ("SELECT * FROM sales", True),
        ("SELECT * FROM nonexistent_table", False),
        ("SELECT employee_id, first_name FROM employees", True),
        ("SELECT bad_column FROM employees", False),
        ("INVALID SQL SYNTAX", False),
    ]
    
    for sql, expected_valid in test_cases:
        print(f"\n{'='*60}")
        print(f"SQL: {sql}")
        print(f"Expected valid: {expected_valid}")
        print('='*60)
        
        result = validate_sql(sql)
        print(f"Actual valid: {result['valid']}")
        
        if result['issues']:
            print(f"Issues: {result['issues']}")
        
        if result['error']:
            print(f"Error: {result['error']}")
        
        # Check if result matches expectation
        status = "PASS" if result['valid'] == expected_valid else "FAIL"
        print(f"Test: {status}")
