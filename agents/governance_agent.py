#!/usr/bin/env python3
"""
Governance Agent - Lab 5 Multi-Agent SQL Pipeline
Enforces governance policies: PII detection, cost estimation, access control
"""

import logging
import re
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass
try:
    from crewai import Agent, Task, LLM
except ImportError:
    from crewai_stub import Agent, Task, LLM

from .base_agent import BaseAgent, AgentResult


logger = logging.getLogger(__name__)


@dataclass
class GovernanceCheck:
    """Result of a governance check"""
    check_name: str
    passed: bool
    severity: str  # low, medium, high, critical
    message: str
    recommendation: Optional[str] = None


class GovernanceAgent(BaseAgent):
    """
    Agent responsible for governance and compliance checks
    
    Responsibilities:
    - PII (Personally Identifiable Information) detection
    - Query cost estimation (for cloud databases)
    - Access control validation
    - Data sensitivity classification
    - Compliance rule enforcement (GDPR, HIPAA, etc.)
    """
    
    # PII patterns to detect
    PII_PATTERNS = {
        "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
        "phone": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        "credit_card": r'\b(?:\d[ -]*?){13,16}\b',
        "ip_address": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
    }
    
    # Sensitive column patterns
    SENSITIVE_COLUMNS = [
        'password', 'passwd', 'pwd', 'secret', 'token', 'key',
        'ssn', 'social', 'tax_id', 'credit_card', 'salary',
        'email', 'phone', 'address', 'dob', 'birth',
        'pii', 'personal', 'confidential', 'private'
    ]
    
    # Cost estimation factors (relative cost units)
    COST_FACTORS = {
        "base_cost": 1,
        "per_table": 2,
        "per_join": 5,
        "per_aggregate": 2,
        "per_where_clause": 1,
        "full_table_scan": 50,
        "order_by": 3,
        "group_by": 4,
        "subquery": 10,
    }
    
    def __init__(self):
        super().__init__(
            name="GovernanceAgent",
            role="Governance and Compliance Agent",
            goal="Enforce data governance policies and compliance rules"
        )
    
    def execute(self, context: Dict[str, Any]) -> AgentResult:
        """
        Run governance checks on SQL query
        
        Context expected keys:
        - sql: SQL to check
        - user_role: Optional - role of requesting user
        - sensitivity_level: Optional - data sensitivity classification
        """
        self._log_execution(context)
        
        try:
            sql = context.get("sql") or context.get("reviewed_sql") or context.get("generated_sql")
            user_role = context.get("user_role", "analyst")
            
            if not sql:
                return self.create_failure_result("No SQL provided for governance check")
            
            self.logger.info(f"Running governance checks on SQL: {sql[:80]}...")
            
            # Run all governance checks
            checks = []
            
            # 1. PII Detection
            checks.append(self._check_pii(sql))
            
            # 2. Sensitive Column Access
            checks.append(self._check_sensitive_columns(sql))
            
            # 3. Cost Estimation
            checks.append(self._estimate_cost(sql))
            
            # 4. Access Control
            checks.append(self._check_access_control(sql, user_role))
            
            # 5. Security Patterns
            checks.append(self._check_security_patterns(sql))
            
            # Aggregate results
            all_passed = all(check.passed for check in checks)
            critical_issues = [c for c in checks if not c.passed and c.severity == "critical"]
            high_issues = [c for c in checks if not c.passed and c.severity == "high"]
            
            # Determine approval
            approved = len(critical_issues) == 0 and len(high_issues) == 0
            
            result_data = {
                "sql": sql,
                "approved": approved,
                "all_checks_passed": all_passed,
                "checks": [
                    {
                        "name": c.check_name,
                        "passed": c.passed,
                        "severity": c.severity,
                        "message": c.message,
                        "recommendation": c.recommendation
                    }
                    for c in checks
                ],
                "critical_issues_count": len(critical_issues),
                "high_issues_count": len(high_issues),
                "user_role": user_role
            }
            
            self.logger.info(
                f"Governance check complete - Approved: {approved}, "
                f"Critical: {len(critical_issues)}, High: {len(high_issues)}"
            )
            
            if approved:
                return self.create_success_result(
                    data=result_data,
                    metadata={"agent_type": "governance", "approved": True}
                )
            else:
                return self.create_failure_result(
                    f"Governance check failed: {len(critical_issues)} critical, {len(high_issues)} high issues",
                    result_data
                )
            
        except Exception as e:
            self.logger.exception("Governance check failed")
            return self.create_failure_result(f"Governance error: {str(e)}")
    
    def _check_pii(self, sql: str) -> GovernanceCheck:
        """Check for PII exposure in query"""
        pii_found = []
        
        for pii_type, pattern in self.PII_PATTERNS.items():
            if re.search(pattern, sql, re.IGNORECASE):
                pii_found.append(pii_type)
        
        if pii_found:
            return GovernanceCheck(
                check_name="PII Detection",
                passed=False,
                severity="high",
                message=f"Potential PII exposure detected: {', '.join(pii_found)}",
                recommendation="Review query for PII handling. Consider masking or aggregation."
            )
        
        return GovernanceCheck(
            check_name="PII Detection",
            passed=True,
            severity="low",
            message="No PII patterns detected in query"
        )
    
    def _check_sensitive_columns(self, sql: str) -> GovernanceCheck:
        """Check for access to sensitive columns"""
        sql_lower = sql.lower()
        
        sensitive_found = [
            col for col in self.SENSITIVE_COLUMNS
            if col in sql_lower
        ]
        
        if sensitive_found:
            return GovernanceCheck(
                check_name="Sensitive Column Access",
                passed=False,
                severity="medium",
                message=f"Access to sensitive columns: {', '.join(sensitive_found)}",
                recommendation="Ensure proper authorization for accessing sensitive data"
            )
        
        return GovernanceCheck(
            check_name="Sensitive Column Access",
            passed=True,
            severity="low",
            message="No sensitive column access detected"
        )
    
    def _estimate_cost(self, sql: str) -> GovernanceCheck:
        """Estimate query execution cost"""
        sql_upper = sql.upper()
        cost = self.COST_FACTORS["base_cost"]
        
        # Count tables (simplified)
        table_count = len(re.findall(r'FROM\s+\w+|JOIN\s+\w+', sql_upper))
        cost += table_count * self.COST_FACTORS["per_table"]
        
        # Count joins
        join_count = len(re.findall(r'JOIN', sql_upper))
        cost += join_count * self.COST_FACTORS["per_join"]
        
        # Count aggregates
        agg_count = len(re.findall(r'COUNT|SUM|AVG|MIN|MAX', sql_upper))
        cost += agg_count * self.COST_FACTORS["per_aggregate"]
        
        # Check for full table scan indicators
        if "WHERE" not in sql_upper and table_count > 0:
            cost += self.COST_FACTORS["full_table_scan"]
        
        # Check for ORDER BY
        if "ORDER BY" in sql_upper:
            cost += self.COST_FACTORS["order_by"]
        
        # Check for GROUP BY
        if "GROUP BY" in sql_upper:
            cost += self.COST_FACTORS["group_by"]
        
        # Check for subqueries
        subquery_count = len(re.findall(r'\(\s*SELECT', sql_upper))
        cost += subquery_count * self.COST_FACTORS["subquery"]
        
        # Determine severity based on cost
        if cost < 20:
            severity = "low"
            passed = True
        elif cost < 50:
            severity = "medium"
            passed = True
        elif cost < 100:
            severity = "high"
            passed = False
        else:
            severity = "critical"
            passed = False
        
        return GovernanceCheck(
            check_name="Cost Estimation",
            passed=passed,
            severity=severity,
            message=f"Estimated query cost: {cost} units",
            recommendation="Consider adding filters, indexes, or query optimization" if not passed else None
        )
    
    def _check_access_control(self, sql: str, user_role: str) -> GovernanceCheck:
        """Check if user role has appropriate access"""
        sql_upper = sql.upper()
        
        # Define role permissions
        role_permissions = {
            "admin": ["SELECT", "INSERT", "UPDATE", "DELETE", "CREATE", "DROP"],
            "analyst": ["SELECT"],
            "developer": ["SELECT", "INSERT", "UPDATE"],
            "viewer": ["SELECT"],
        }
        
        allowed = role_permissions.get(user_role.lower(), ["SELECT"])
        
        # Check query type
        query_type = None
        for query_prefix in ["SELECT", "INSERT", "UPDATE", "DELETE", "CREATE", "DROP"]:
            if sql_upper.startswith(query_prefix):
                query_type = query_prefix
                break
        
        if query_type and query_type not in allowed:
            return GovernanceCheck(
                check_name="Access Control",
                passed=False,
                severity="critical",
                message=f"Role '{user_role}' not authorized for {query_type} operations",
                recommendation="Contact administrator for elevated permissions"
            )
        
        return GovernanceCheck(
            check_name="Access Control",
            passed=True,
            severity="low",
            message=f"Access granted for role '{user_role}'"
        )
    
    def _check_security_patterns(self, sql: str) -> GovernanceCheck:
        """Check for dangerous security patterns"""
        issues = []
        sql_upper = sql.upper()
        
        # Check for SQL injection risks
        dangerous = [
            (r';\s*EXEC\s*\(', "Dynamic execution detected"),
            (r'UNION\s+ALL\s+SELECT\s+NULL', "Potential UNION injection"),
            (r'OR\s+\'\d+\'\s*=\s*\'\d+\'', "Boolean-based injection pattern"),
            (r'--\s*$', "Comment-based injection"),
            (r';\s*SHUTDOWN', "Database shutdown attempt"),
        ]
        
        for pattern, message in dangerous:
            if re.search(pattern, sql, re.IGNORECASE):
                issues.append(message)
        
        if issues:
            return GovernanceCheck(
                check_name="Security Patterns",
                passed=False,
                severity="critical",
                message=f"Security risks detected: {'; '.join(issues)}",
                recommendation="Reject query and alert security team"
            )
        
        return GovernanceCheck(
            check_name="Security Patterns",
            passed=True,
            severity="low",
            message="No security risks detected"
        )


def create_governance_agent() -> Agent:
    """
    Create CrewAI Agent instance for governance
    
    Returns:
        CrewAI Agent configured for governance checks
    """
    return Agent(
        role="Governance and Compliance Agent",
        goal="Enforce data governance policies and compliance rules",
        backstory="""You are a data governance specialist with expertise in privacy,
compliance, and security. You ensure all data access adheres to organizational policies,
regulatory requirements (GDPR, HIPAA), and security best practices. You protect
sensitive data and prevent unauthorized access.""",
        verbose=True,
        allow_delegation=False,
        llm=LLM(
            model="grok/grok-2-1212",
            temperature=0.1
        )
    )


# Standalone function
def check_governance(sql: str, user_role: str = "analyst") -> Dict[str, Any]:
    """
    Standalone function for governance check
    
    Args:
        sql: SQL to check
        user_role: User role for access control
        
    Returns:
        Governance check result
    """
    agent = GovernanceAgent()
    context = {"sql": sql, "user_role": user_role}
    
    result = agent.execute(context)
    
    return {
        "approved": result.data.get("approved", False) if result.data else False,
        "checks": result.data.get("checks", []) if result.data else [],
        "error": result.error
    }


if __name__ == "__main__":
    # Test the governance agent
    test_cases = [
        ("SELECT * FROM employees", "analyst"),
        ("SELECT email, salary FROM employees", "analyst"),
        ("DELETE FROM employees WHERE employee_id = 1", "analyst"),
        ("DROP TABLE employees", "viewer"),
        ("SELECT * FROM sales; DROP TABLE sales --", "admin"),
    ]
    
    for sql, role in test_cases:
        print(f"\n{'='*60}")
        print(f"SQL: {sql[:50]}...")
        print(f"Role: {role}")
        print('='*60)
        
        result = check_governance(sql, role)
        print(f"Approved: {result['approved']}")
        
        for check in result.get('checks', []):
            status = "PASS" if check['passed'] else "FAIL"
            print(f"  [{status}] {check['name']}: {check['message']}")
        
        if result['error']:
            print(f"Error: {result['error']}")
