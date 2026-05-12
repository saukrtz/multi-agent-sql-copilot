#!/usr/bin/env python3
"""
Groq API Client - Lab 5 Multi-Agent SQL Pipeline
Provides LLM capabilities via Groq API (Llama 3.1 8B)
Features: Retry logic, error handling, structured output
"""

import json
import logging
import time
from typing import Dict, List, Optional, Any
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)

from config import get_config


# Configure logging
logger = logging.getLogger(__name__)


class GroqAPIError(Exception):
    """Custom exception for Groq API errors"""
    pass


class GroqClient:
    """
    Client for Groq API with Llama 3.1 8B model
    
    Features:
    - Exponential backoff retry mechanism
    - Structured JSON output parsing
    - Request/response logging
    - Timeout handling
    """
    
    def __init__(self):
        self.config = get_config()
        self.api_key = self.config.groq_api_key
        self.base_url = self.config.groq_base_url
        self.model = self.config.groq_model
        self.timeout = 60
        
        # Import groq here to avoid hard dependency
        try:
            from groq import Groq
            self.client = Groq(api_key=self.api_key)
        except ImportError:
            logger.warning("groq library not installed, using requests fallback")
            self.client = None
        
        logger.info(f"GroqClient initialized with model: {self.model}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2000,
        response_format: Optional[str] = "json"
    ) -> Dict[str, Any]:
        """
        Generate text using Groq API with retry logic
        
        Args:
            prompt: User prompt/query
            system_message: System context for the LLM
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            response_format: Expected response format
            
        Returns:
            Parsed JSON response or text response
            
        Raises:
            GroqAPIError: If API call fails after retries
        """
        start_time = time.time()
        
        messages = []
        if system_message:
            messages.append({
                "role": "system",
                "content": system_message
            })
        messages.append({
            "role": "user",
            "content": prompt
        })
        
        try:
            logger.debug(f"Sending request to Groq API")
            
            if self.client:
                # Use groq library
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=self.timeout
                )
                
                content = response.choices[0].message.content
            else:
                # Fallback to requests
                import requests
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
                
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                result = response.json()
                content = result["choices"][0]["message"]["content"]
            
            latency = time.time() - start_time
            logger.info(f"Groq API call completed in {latency:.2f}s")
            
            # Try to parse JSON if requested
            if response_format == "json":
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    return {"response": content, "format": "text"}
            
            return {"response": content, "format": "text"}
            
        except Exception as e:
            logger.error(f"Groq API error: {str(e)}")
            raise GroqAPIError(f"API error: {str(e)}")
    
    def generate_sql(
        self,
        natural_query: str,
        schema_context: str,
        history: Optional[List[Dict]] = None
    ) -> Dict[str, Any]:
        """
        Specialized method for SQL generation
        
        Args:
            natural_query: Natural language query description
            schema_context: Database schema information
            history: Previous query context (optional)
            
        Returns:
            Dict containing generated SQL and metadata
        """
        system_message = """You are an expert SQL generator for data engineering.
Your task is to convert natural language queries into valid, optimized SQL.

Rules:
1. Always return valid SQL syntax for SQLite
2. Use appropriate JOINs, WHERE clauses, and aggregations
3. Include comments explaining complex logic
4. Return response in JSON format with keys: "sql", "explanation", "tables_used"
5. Never generate DROP, DELETE without WHERE, or TRUNCATE statements
6. Prefer parameterized queries for user input

Example response format:
{
    "sql": "SELECT * FROM sales WHERE date >= '2024-01-01'",
    "explanation": "Retrieves sales records from 2024 onwards",
    "tables_used": ["sales"]
}"""

        context = f"""
Database Schema:
{schema_context}

User Query:
{natural_query}
"""
        
        if history:
            context += f"\n\nPrevious Context:\n{json.dumps(history, indent=2)}"
        
        return self.generate(
            prompt=context,
            system_message=system_message,
            temperature=0.1,
            max_tokens=1500,
            response_format="json"
        )
    
    def review_sql(
        self,
        sql_query: str,
        schema_context: str,
        query_intent: str
    ) -> Dict[str, Any]:
        """
        Review and optimize SQL query
        
        Args:
            sql_query: SQL query to review
            schema_context: Database schema information
            query_intent: Original user intent
            
        Returns:
            Dict containing reviewed SQL and recommendations
        """
        system_message = """You are an SQL optimization expert and code reviewer.
Review SQL queries for performance, security, and best practices.

Review Checklist:
1. Index usage - Are appropriate indexes being used?
2. Query efficiency - Can this be optimized?
3. Security - Are there SQL injection risks?
4. Readability - Is the code well-formatted?
5. Correctness - Does it match the user intent?

Return JSON with keys:
- "reviewed_sql": Optimized SQL
- "issues_found": List of issues (if any)
- "recommendations": Optimization suggestions
- "risk_level": "low"/"medium"/"high"
- "approval_status": "approved"/"needs_revision"
"""

        prompt = f"""
Original Query Intent: {query_intent}

Schema Context:
{schema_context}

SQL to Review:
```sql
{sql_query}
```

Please review this SQL query and provide your assessment."""

        return self.generate(
            prompt=prompt,
            system_message=system_message,
            temperature=0.2,
            max_tokens=1500,
            response_format="json"
        )


# Singleton instance
_client: Optional[GroqClient] = None


def get_groq_client() -> GroqClient:
    """Get or create singleton Groq client"""
    global _client
    if _client is None:
        _client = GroqClient()
    return _client


if __name__ == "__main__":
    # Test the client
    try:
        client = get_groq_client()
        
        # Test simple generation
        result = client.generate(
            prompt="What is 2 + 2?",
            system_message="You are a helpful assistant",
            temperature=0.1
        )
        
        print("Test Result:")
        print(json.dumps(result, indent=2))
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
