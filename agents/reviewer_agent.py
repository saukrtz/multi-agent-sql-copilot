#!/usr/bin/env python3
"""
SQL Reviewer Agent - Lab 5 Multi-Agent SQL Pipeline
Reviews and optimizes SQL queries for performance and security
"""

import logging
import re
from typing import Dict, Any, List, Optional
try:
    from crewai import Agent, Task, LLM
except ImportError:
    from crewai_stub import Agent, Task, LLM

from .base_agent import BaseAgent, AgentResult
from groq_client import get_groq_client


logger = logging.getLogger(__name__)


class SQLReviewerAgent(BaseAgent):
    """
    Agent responsible for reviewing and optimizing SQL queries
    
    Responsibilities:
    - Check query performance (indexes, joins, aggregations)
    - Identify security risks (SQL injection, data exposure)
    - Verify correctness against user intent
    - Suggest optimizations and best practices
    - Approve or reject with feedback
    """
    
    # Performance anti-patterns to detect
    ANTI_PATTERNS = {
        "SELECT *": "Avoid SELECT * - specify only needed columns",
        "Implicit JOIN": "Use explicit JOIN syntax for clarity",
        "Missing WHERE": "Consider adding filters to reduce result set",
        "N+1 Query": "Potential N+1 problem - consider batching",
        "Full Table Scan": "May cause full table scan without index",
    }
    
    def __init__(self):
        super().__init__(
            name="SQLReviewer",
            role="SQL Reviewer Agent",
            goal="Review SQL queries for performance, security, and correctness"
        )
        self.groq = get_groq_client()
    
    def execute(self, context: Dict[str, Any]) -> AgentResult:
        """
        Review SQL query from generator agent
        
        Context expected keys:
        - generated_sql: SQL to review
        - original_query: User's natural language query
        - schema_context: Database schema information
        - explanation: Generator's explanation of the SQL
        """
        self._log_execution(context)
        
        try:
            generated_sql = context.get("generated_sql")
            original_query = context.get("original_query")
            schema_context = context.get("schema_context", "")
            
            if not generated_sql:
                return self.create_failure_result("No SQL provided for review")
            
            # Automated checks
            automated_issues = self._automated_review(generated_sql)
            
            # LLM-based review
            self.logger.info(f"Reviewing SQL: {generated_sql[:80]}...")
            
            llm_review = self.groq.review_sql(
                sql_query=generated_sql,
                schema_context=schema_context,
                query_intent=original_query or "Unknown"
            )
            
            # Merge automated and LLM findings
            all_issues = automated_issues + llm_review.get("issues_found", [])
            
            # Determine approval
            risk_level = llm_review.get("risk_level", "medium")
            approval_status = llm_review.get("approval_status", "needs_revision")
            
            # Auto-approve if no issues found
            if not all_issues and risk_level == "low":
                approval_status = "approved"
            
            reviewed_sql = llm_review.get("reviewed_sql", generated_sql)
            recommendations = llm_review.get("recommendations", [])
            
            result_data = {
                "original_sql": generated_sql,
                "reviewed_sql": reviewed_sql,
                "approval_status": approval_status,
                "risk_level": risk_level,
                "issues_found": all_issues,
                "recommendations": recommendations,
                "automated_checks": automated_issues,
                "original_query": original_query
            }
            
            self.logger.info(f"Review complete - Status: {approval_status}, Risk: {risk_level}")
            
            return self.create_success_result(
                data=result_data,
                metadata={
                    "agent_type": "reviewer",
                    "issue_count": len(all_issues)
                }
            )
            
        except Exception as e:
            self.logger.exception("SQL review failed")
            return self.create_failure_result(f"Review error: {str(e)}")
    
    def _automated_review(self, sql: str) -> List[str]:
        """Run automated checks on SQL"""
        issues = []
        sql_upper = sql.upper()
        
        # Check for SELECT *
        if re.search(r'SELECT\s+\*', sql_upper):
            issues.append(self.ANTI_PATTERNS["SELECT *"])
        
        # Check for implicit joins (old comma syntax)
        if re.search(r'FROM\s+\w+\s*,\s*\w+', sql, re.IGNORECASE):
            issues.append(self.ANTI_PATTERNS["Implicit JOIN"])
        
        # Check for missing WHERE in SELECT
        if (sql_upper.startswith("SELECT") and 
            "WHERE" not in sql_upper and 
            "GROUP BY" not in sql_upper):
            # This might be intentional (aggregation), so lower severity
            pass  # Don't flag this as it's common for aggregations
        
        # Check for potential injection risks
        suspicious_patterns = [
            r';\s*DROP\s',
            r';\s*DELETE\s',
            r'UNION\s+SELECT',
            r'OR\s+1\s*=\s*1',
            r'--\s*$',
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, sql, re.IGNORECASE):
                issues.append(f"Potential SQL injection pattern detected: {pattern}")
        
        return issues
    
    def _calculate_complexity_score(self, sql: str) -> int:
        """Calculate query complexity score (0-100)"""
        score = 0
        sql_upper = sql.upper()
        
        # Add points for various complexity factors
        score += len(re.findall(r'JOIN', sql_upper)) * 5
        score += len(re.findall(r'SUBQUERY|SELECT.*SELECT', sql_upper)) * 10
        score += len(re.findall(r'GROUP BY', sql_upper)) * 3
        score += len(re.findall(r'ORDER BY', sql_upper)) * 2
        score += len(re.findall(r'UNION|INTERSECT|EXCEPT', sql_upper)) * 5
        score += len(re.findall(r'WINDOW|OVER\s*\(', sql_upper)) * 8
        score += len(re.findall(r'CTE|WITH\s+\w+\s+AS', sql_upper)) * 4
        
        # Cap at 100
        return min(score, 100)


def create_reviewer_agent() -> Agent:
    """
    Create CrewAI Agent instance for SQL review
    
    Returns:
        CrewAI Agent configured for SQL review
    """
    return Agent(
        role="SQL Reviewer Agent",
        goal="Review SQL queries for performance, security, and correctness",
        backstory="""You are a senior database administrator and SQL optimization expert.
You have years of experience tuning queries, identifying security vulnerabilities, and
ensuring SQL adheres to best practices. You are thorough, detail-oriented, and always
provide actionable feedback.""",
        verbose=True,
        allow_delegation=False,
        llm=LLM(
            model="grok/grok-2-1212",
            temperature=0.2
        )
    )


# Standalone function
def review_sql(
    generated_sql: str,
    original_query: str,
    schema_context: str
) -> Dict[str, Any]:
    """
    Standalone function for SQL review
    
    Args:
        generated_sql: SQL to review
        original_query: Original natural language query
        schema_context: Database schema
        
    Returns:
        Review result with status and recommendations
    """
    agent = SQLReviewerAgent()
    context = {
        "generated_sql": generated_sql,
        "original_query": original_query,
        "schema_context": schema_context
    }
    
    result = agent.execute(context)
    
    if result.success:
        return {
            "approved": result.data.get("approval_status") == "approved",
            "reviewed_sql": result.data.get("reviewed_sql"),
            "risk_level": result.data.get("risk_level"),
            "issues": result.data.get("issues_found", []),
            "recommendations": result.data.get("recommendations", [])
        }
    else:
        return {
            "approved": False,
            "error": result.error
        }


if __name__ == "__main__":
    # Test the reviewer
    test_sql = """
    SELECT * FROM sales s, employees e 
    WHERE s.employee_id = e.employee_id
    """
    
    result = review_sql(
        generated_sql=test_sql,
        original_query="Show sales with employee info",
        schema_context="Tables: sales, employees"
    )
    
    print("Review Result:")
    print(f"Approved: {result.get('approved')}")
    print(f"Risk Level: {result.get('risk_level')}")
    print(f"Issues: {result.get('issues', [])}")
    print(f"Recommendations: {result.get('recommendations', [])}")
