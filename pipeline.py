#!/usr/bin/env python3
"""
Multi-Agent SQL Pipeline - Lab 5
CrewAI-based orchestration for collaborative SQL generation and execution
"""

import logging
import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

try:
    from crewai import Crew, Process, Task
    from crewai.task import TaskOutput
except ImportError:
    from crewai_stub import Crew, Process, Task
    TaskOutput = dict

from config import get_config
from database import get_database, init_database
from groq_client import get_groq_client as get_grok_client

from agents import (
    create_generator_agent,
    create_reviewer_agent,
    create_executor_agent,
    create_validation_agent,
    create_governance_agent,
    SQLGeneratorAgent,
    SQLReviewerAgent,
    SQLExecutorAgent,
    SQLValidationAgent,
    GovernanceAgent
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Complete result from the multi-agent pipeline"""
    success: bool
    user_query: str
    generated_sql: Optional[str]
    reviewed_sql: Optional[str]
    final_sql: Optional[str]
    execution_result: Optional[Dict[str, Any]]
    error: Optional[str]
    execution_time_ms: float
    agents_involved: List[str]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=indent, default=str)


class MultiAgentSQLPipeline:
    """
    Main orchestrator for the multi-agent SQL pipeline
    
    Implements the collaborative workflow:
    1. Generator Agent -> Creates SQL from natural language
    2. Reviewer Agent -> Reviews and optimizes SQL
    3. Validation Agent -> Validates schema compliance
    4. Governance Agent -> Enforces policies
    5. Executor Agent -> Executes the final SQL
    """
    
    def __init__(self, enable_all_agents: bool = True):
        self.config = get_config()
        self.db = get_database()
        self.groq = get_grok_client()
        self.enable_all_agents = enable_all_agents
        
        # Initialize agents
        self._init_agents()
        
        # Initialize CrewAI
        self._init_crew()
        
        logger.info("MultiAgentSQLPipeline initialized")
    
    def _init_agents(self):
        """Initialize all agent instances"""
        # Standalone agents (for direct execution)
        self.generator = SQLGeneratorAgent()
        self.reviewer = SQLReviewerAgent()
        self.executor = SQLExecutorAgent()
        self.validator = SQLValidationAgent()
        self.governance = GovernanceAgent()
        
        # CrewAI agents (for orchestration)
        self.crew_generator = create_generator_agent()
        self.crew_reviewer = create_reviewer_agent()
        self.crew_executor = create_executor_agent()
        
        if self.enable_all_agents:
            self.crew_validator = create_validation_agent()
            self.crew_governance = create_governance_agent()
    
    def _init_crew(self):
        """Initialize CrewAI crew with tasks"""
        # We'll create tasks dynamically during execution
        # This allows for flexible task chaining
        self.crew = None
    
    def execute(
        self,
        user_query: str,
        output_format: str = "json",
        max_rows: int = 1000,
        user_role: str = "analyst"
    ) -> PipelineResult:
        """
        Execute the full multi-agent pipeline
        
        Args:
            user_query: Natural language query
            output_format: Output format for results
            max_rows: Maximum rows to return
            user_role: User role for governance checks
            
        Returns:
            PipelineResult with complete execution details
        """
        import time
        start_time = time.time()
        
        agents_involved = []
        generated_sql = None
        reviewed_sql = None
        final_sql = None
        execution_result = None
        error = None
        
        try:
            logger.info(f"Starting pipeline for query: '{user_query[:50]}...'")
            
            # Step 1: SQL Generation
            logger.info("Step 1: SQL Generation")
            agents_involved.append("generator")
            
            gen_result = self.generator.execute({
                "user_query": user_query,
                "history": []
            })
            
            if not gen_result.success:
                error = f"Generation failed: {gen_result.error}"
                logger.error(error)
                return self._create_error_result(
                    user_query, error, agents_involved, start_time
                )
            
            generated_sql = gen_result.data.get("generated_sql")
            schema_context = gen_result.data.get("schema_context")
            
            logger.info(f"Generated SQL: {generated_sql[:80]}...")
            
            # Step 2: SQL Review
            logger.info("Step 2: SQL Review")
            agents_involved.append("reviewer")
            
            review_result = self.reviewer.execute({
                "generated_sql": generated_sql,
                "original_query": user_query,
                "schema_context": schema_context,
                "explanation": gen_result.data.get("explanation", "")
            })
            
            if review_result.success:
                reviewed_sql = review_result.data.get("reviewed_sql", generated_sql)
                approval_status = review_result.data.get("approval_status", "approved")
                
                if approval_status != "approved":
                    logger.warning(f"SQL not approved: {review_result.data.get('issues_found')}")
                    # Continue but flag the issues
            else:
                logger.warning(f"Review failed: {review_result.error}")
                # Continue with original SQL
                reviewed_sql = generated_sql
            
            final_sql = reviewed_sql or generated_sql
            
            # Step 3: Validation (if enabled)
            if self.enable_all_agents:
                logger.info("Step 3: Schema Validation")
                agents_involved.append("validator")
                
                val_result = self.validator.execute({
                    "sql": final_sql,
                    "schema_context": schema_context
                })
                
                if not val_result.success:
                    logger.warning(f"Validation failed: {val_result.error}")
                    # Don't fail the pipeline, just log
            
            # Step 4: Governance Check (if enabled)
            if self.enable_all_agents:
                logger.info("Step 4: Governance Check")
                agents_involved.append("governance")
                
                gov_result = self.governance.execute({
                    "sql": final_sql,
                    "user_role": user_role
                })
                
                if not gov_result.success:
                    error = f"Governance check failed: {gov_result.error}"
                    logger.error(error)
                    return self._create_error_result(
                        user_query, error, agents_involved, start_time,
                        generated_sql, reviewed_sql, final_sql
                    )
            
            # Step 5: SQL Execution
            logger.info("Step 5: SQL Execution")
            agents_involved.append("executor")
            
            exec_result = self.executor.execute({
                "reviewed_sql": final_sql,
                "output_format": output_format,
                "max_rows": max_rows
            })
            
            if exec_result.success:
                execution_result = exec_result.data
                logger.info(f"Execution successful: {execution_result['row_count']} rows")
            else:
                error = f"Execution failed: {exec_result.error}"
                logger.error(error)
            
            # Calculate execution time
            execution_time = (time.time() - start_time) * 1000
            
            # Compile final result
            return PipelineResult(
                success=error is None,
                user_query=user_query,
                generated_sql=generated_sql,
                reviewed_sql=reviewed_sql,
                final_sql=final_sql,
                execution_result=execution_result,
                error=error,
                execution_time_ms=round(execution_time, 2),
                agents_involved=agents_involved,
                metadata={
                    "timestamp": datetime.now().isoformat(),
                    "output_format": output_format,
                    "user_role": user_role,
                    "review_approved": review_result.success and review_result.data.get("approval_status") == "approved" if review_result.success else False
                }
            )
            
        except Exception as e:
            logger.exception("Pipeline execution failed")
            error = f"Pipeline error: {str(e)}"
            return self._create_error_result(
                user_query, error, agents_involved, start_time,
                generated_sql, reviewed_sql, final_sql
            )
    
    def _create_error_result(
        self,
        user_query: str,
        error: str,
        agents_involved: List[str],
        start_time: float,
        generated_sql: Optional[str] = None,
        reviewed_sql: Optional[str] = None,
        final_sql: Optional[str] = None
    ) -> PipelineResult:
        """Create error result"""
        import time
        execution_time = (time.time() - start_time) * 1000
        
        return PipelineResult(
            success=False,
            user_query=user_query,
            generated_sql=generated_sql,
            reviewed_sql=reviewed_sql,
            final_sql=final_sql,
            execution_result=None,
            error=error,
            execution_time_ms=round(execution_time, 2),
            agents_involved=agents_involved,
            metadata={"timestamp": datetime.now().isoformat()}
        )
    
    def execute_with_retry(
        self,
        user_query: str,
        max_retries: int = 3,
        **kwargs
    ) -> PipelineResult:
        """
        Execute pipeline with retry logic
        
        Args:
            user_query: Natural language query
            max_retries: Maximum retry attempts
            **kwargs: Additional arguments for execute()
            
        Returns:
            PipelineResult
        """
        from tenacity import retry, stop_after_attempt, wait_exponential
        
        last_error = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Pipeline attempt {attempt + 1}/{max_retries}")
                result = self.execute(user_query, **kwargs)
                
                if result.success:
                    result.metadata["retry_attempts"] = attempt + 1
                    return result
                
                last_error = result.error
                logger.warning(f"Attempt {attempt + 1} failed: {last_error}")
                
            except Exception as e:
                last_error = str(e)
                logger.exception(f"Attempt {attempt + 1} exception")
        
        # All retries failed
        return PipelineResult(
            success=False,
            user_query=user_query,
            generated_sql=None,
            reviewed_sql=None,
            final_sql=None,
            execution_result=None,
            error=f"All {max_retries} attempts failed. Last error: {last_error}",
            execution_time_ms=0,
            agents_involved=[],
            metadata={
                "timestamp": datetime.now().isoformat(),
                "retry_attempts": max_retries,
                "final_status": "max_retries_exceeded"
            }
        )
    
    def get_agent_metrics(self) -> Dict[str, Any]:
        """Get metrics from all agents"""
        return {
            "generator": self.generator.get_metrics(),
            "reviewer": self.reviewer.get_metrics(),
            "executor": self.executor.get_metrics(),
            "validator": self.validator.get_metrics(),
            "governance": self.governance.get_metrics()
        }


# Convenience functions
def run_pipeline(
    user_query: str,
    output_format: str = "json",
    max_rows: int = 1000,
    enable_all_agents: bool = True
) -> Dict[str, Any]:
    """
    Run the multi-agent pipeline (standalone function)
    
    Args:
        user_query: Natural language query
        output_format: Output format
        max_rows: Maximum rows to return
        enable_all_agents: Enable validation and governance agents
        
    Returns:
        Pipeline result as dictionary
    """
    pipeline = MultiAgentSQLPipeline(enable_all_agents=enable_all_agents)
    result = pipeline.execute(
        user_query=user_query,
        output_format=output_format,
        max_rows=max_rows
    )
    return result.to_dict()


def run_with_retry(
    user_query: str,
    max_retries: int = 3,
    **kwargs
) -> Dict[str, Any]:
    """Run pipeline with retry mechanism"""
    pipeline = MultiAgentSQLPipeline()
    result = pipeline.execute_with_retry(
        user_query=user_query,
        max_retries=max_retries,
        **kwargs
    )
    return result.to_dict()


if __name__ == "__main__":
    # Initialize database
    print("Initializing database...")
    init_database()
    
    # Create pipeline
    print("Creating pipeline...")
    pipeline = MultiAgentSQLPipeline(enable_all_agents=True)
    
    # Test queries
    test_queries = [
        "Show total sales by region",
        "Which employee has the highest salary?",
        "List products with low stock",
        "Calculate revenue for each department",
    ]
    
    for query in test_queries:
        print(f"\n{'='*70}")
        print(f"Query: {query}")
        print('='*70)
        
        result = pipeline.execute(
            user_query=query,
            output_format="table"
        )
        
        if result.success:
            print(f"\nGenerated SQL:\n{result.final_sql}")
            print(f"\nExecution Time: {result.execution_time_ms}ms")
            print(f"Agents Used: {', '.join(result.agents_involved)}")
            
            if result.execution_result:
                print(f"\nResults ({result.execution_result['row_count']} rows):")
                print(result.execution_result['formatted_output'])
        else:
            print(f"\nError: {result.error}")
        
        print(f"\n{'='*70}")
    
    # Show agent metrics
    print("\n\nAGENT METRICS:")
    metrics = pipeline.get_agent_metrics()
    print(json.dumps(metrics, indent=2))
