#!/usr/bin/env python3
"""
SQL Generator Agent - Lab 5 Multi-Agent SQL Pipeline
Generates SQL queries from natural language using LLM
"""

import json
import logging
from typing import Dict, Any, Optional
try:
    from crewai import Agent, Task, LLM
except ImportError:
    from crewai_stub import Agent, Task, LLM

from .base_agent import BaseAgent, AgentResult
from groq_client import get_groq_client
from database import get_database


logger = logging.getLogger(__name__)


class SQLGeneratorAgent(BaseAgent):
    """
    Agent responsible for converting natural language to SQL
    
    Responsibilities:
    - Parse user intent from natural language
    - Generate syntactically correct SQL
    - Use database schema context for accurate query generation
    - Handle complex aggregations, joins, and filters
    """
    
    def __init__(self):
        super().__init__(
            name="SQLGenerator",
            role="SQL Generator Agent",
            goal="Convert natural language queries into accurate, optimized SQL"
        )
        self.groq = get_groq_client()
        self.db = get_database()
    
    def execute(self, context: Dict[str, Any]) -> AgentResult:
        """
        Generate SQL from natural language query
        
        Context expected keys:
        - user_query: Natural language query string
        - history: Optional list of previous queries for context
        """
        self._log_execution(context)
        
        try:
            user_query = context.get("user_query")
            if not user_query:
                return self.create_failure_result("No user_query provided in context")
            
            # Get schema context
            schema_context = self.db.get_schema_context()
            
            # Get history if available
            history = context.get("history", [])
            
            # Generate SQL using Grok LLM
            self.logger.info(f"Generating SQL for: '{user_query[:50]}...'")
            
            llm_response = self.groq.generate_sql(
                natural_query=user_query,
                schema_context=schema_context,
                history=history
            )
            
            # Extract SQL from response
            if "sql" in llm_response:
                generated_sql = llm_response["sql"]
                explanation = llm_response.get("explanation", "")
                tables_used = llm_response.get("tables_used", [])
                estimated_rows = llm_response.get("estimated_rows", 0)
            else:
                # Fallback if response is not structured JSON
                response_text = llm_response.get("response", "")
                # Try to extract SQL from code blocks
                generated_sql = self._extract_sql_from_text(response_text)
                explanation = "Extracted from unstructured response"
                tables_used = []
                estimated_rows = 0
            
            # Validate generated SQL is not empty
            if not generated_sql or not generated_sql.strip():
                return self.create_failure_result("Generated SQL is empty")
            
            result_data = {
                "generated_sql": generated_sql,
                "original_query": user_query,
                "explanation": explanation,
                "tables_used": tables_used,
                "estimated_rows": estimated_rows,
                "schema_context": schema_context
            }
            
            self.logger.info(f"Generated SQL: {generated_sql[:80]}...")
            
            return self.create_success_result(
                data=result_data,
                metadata={
                    "agent_type": "generator",
                    "llm_model": self.groq.model
                }
            )
            
        except Exception as e:
            self.logger.exception("SQL generation failed")
            return self.create_failure_result(f"SQL generation error: {str(e)}")
    
    def _extract_sql_from_text(self, text: str) -> str:
        """Extract SQL from unstructured text (fallback)"""
        import re
        
        # Look for SQL in code blocks
        code_block_pattern = r'```sql\s*(.*?)```'
        matches = re.findall(code_block_pattern, text, re.DOTALL | re.IGNORECASE)
        
        if matches:
            return matches[0].strip()
        
        # Look for SELECT statements
        select_pattern = r'(SELECT\s+.*?;)'
        matches = re.findall(select_pattern, text, re.DOTALL | re.IGNORECASE)
        
        if matches:
            return matches[0].strip()
        
        # Return the whole text if no patterns found
        return text.strip()


def create_generator_agent() -> Agent:
    """
    Create CrewAI Agent instance for SQL generation
    
    Returns:
        CrewAI Agent configured for SQL generation
    """
    return Agent(
        role="SQL Generator Agent",
        goal="Convert natural language queries into accurate, optimized SQL statements",
        backstory="""You are an expert SQL developer with deep knowledge of database schemas,
query optimization, and data analysis. You excel at understanding user intent and translating
it into precise SQL queries. You always consider table relationships, indexes, and best
practices when generating SQL.""",
        verbose=True,
        allow_delegation=False,
        llm=LLM(
            model="grok/grok-2-1212",
            temperature=0.1
        )
    )


# Factory function for standalone usage
def generate_sql(user_query: str, history: Optional[list] = None) -> Dict[str, Any]:
    """
    Standalone function for SQL generation
    
    Args:
        user_query: Natural language query
        history: Optional conversation history
        
    Returns:
        Dictionary with generated SQL and metadata
    """
    agent = SQLGeneratorAgent()
    context = {"user_query": user_query, "history": history or []}
    result = agent.execute(context)
    
    return {
        "success": result.success,
        "sql": result.data.get("generated_sql") if result.success else None,
        "explanation": result.data.get("explanation") if result.success else None,
        "error": result.error
    }


if __name__ == "__main__":
    # Test the agent
    from database import init_database
    
    # Initialize database
    init_database()
    
    # Test generation
    test_queries = [
        "Show me total sales by region",
        "Which employee made the most sales in January 2024?",
        "List all products with stock less than 50 units"
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print('='*60)
        
        result = generate_sql(query)
        
        if result["success"]:
            print(f"SQL: {result['sql']}")
            print(f"Explanation: {result['explanation']}")
        else:
            print(f"Error: {result['error']}")
