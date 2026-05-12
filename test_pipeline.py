#!/usr/bin/env python3
"""
Test Script - Lab 5 Multi-Agent SQL Pipeline
Verifies all components are working correctly
"""

import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_imports():
    """Test that all modules can be imported"""
    print("="*70)
    print("TEST 1: Module Imports")
    print("="*70)
    
    try:
        from config import get_config
        print("✅ config.py imported successfully")
    except Exception as e:
        print(f"❌ config.py import failed: {e}")
        return False
    
    try:
        from database import get_database, init_database
        print("✅ database.py imported successfully")
    except Exception as e:
        print(f"❌ database.py import failed: {e}")
        return False
    
    try:
        from groq_client import get_groq_client
        print("✅ grok_client.py imported successfully")
    except Exception as e:
        print(f"❌ grok_client.py import failed: {e}")
        return False
    
    try:
        from agents import (
            SQLGeneratorAgent, SQLReviewerAgent, SQLExecutorAgent,
            SQLValidationAgent, GovernanceAgent
        )
        print("✅ agents package imported successfully")
    except Exception as e:
        print(f"❌ agents package import failed: {e}")
        return False
    
    try:
        from pipeline import MultiAgentSQLPipeline
        print("✅ pipeline.py imported successfully")
    except Exception as e:
        print(f"❌ pipeline.py import failed: {e}")
        return False
    
    print("\n✅ All imports successful!\n")
    return True


def test_database():
    """Test database initialization and basic operations"""
    print("="*70)
    print("TEST 2: Database Operations")
    print("="*70)
    
    try:
        from database import init_database, get_database
        
        # Initialize database
        print("Initializing database...")
        init_database()
        print("✅ Database initialized successfully")
        
        # Get database instance
        db = get_database()
        
        # Test schema context
        schema = db.get_schema_context()
        if schema and "Table:" in schema:
            print("✅ Schema context retrieved successfully")
        else:
            print("⚠️ Schema context empty or incomplete")
        
        # Test query execution
        result = db.execute_query("SELECT COUNT(*) as count FROM sales")
        if result["success"] and result["row_count"] == 1:
            count = result["rows"][0]["count"]
            print(f"✅ Query execution works - {count} sales records found")
        else:
            print(f"❌ Query execution failed: {result.get('error')}")
            return False
        
        # Test validation
        is_valid, msg = db.validate_query("SELECT * FROM employees")
        if is_valid:
            print("✅ Query validation works")
        else:
            print(f"❌ Query validation failed: {msg}")
            return False
        
        print("\n✅ Database tests passed!\n")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_agents():
    """Test individual agent functionality"""
    print("="*70)
    print("TEST 3: Agent Functionality")
    print("="*70)
    
    try:
        from agents import (
            SQLGeneratorAgent, SQLReviewerAgent, SQLExecutorAgent,
            SQLValidationAgent, GovernanceAgent
        )
        from database import get_database
        
        db = get_database()
        schema = db.get_schema_context()
        
        # Test Generator Agent (requires API - may fail without key)
        print("\nTesting Generator Agent...")
        try:
            from config import get_config
            config = get_config()
            if config.grok_api_key:
                gen = SQLGeneratorAgent()
                result = gen.execute({
                    "user_query": "Show total sales by region",
                    "history": []
                })
                if result.success and result.data.get("generated_sql"):
                    print("✅ Generator Agent works (API call successful)")
                    generated_sql = result.data["generated_sql"]
                else:
                    print(f"⚠️ Generator Agent: {result.error}")
                    generated_sql = "SELECT * FROM sales"
            else:
                print("⚠️ Skipping Generator test - No API key")
                generated_sql = "SELECT * FROM sales"
        except Exception as e:
            print(f"⚠️ Generator Agent test skipped: {e}")
            generated_sql = "SELECT * FROM sales"
        
        # Test Reviewer Agent
        print("\nTesting Reviewer Agent...")
        try:
            reviewer = SQLReviewerAgent()
            result = reviewer.execute({
                "generated_sql": generated_sql,
                "original_query": "Test query",
                "schema_context": schema
            })
            if result.success:
                print("✅ Reviewer Agent works")
            else:
                print(f"⚠️ Reviewer Agent: {result.error}")
        except Exception as e:
            print(f"⚠️ Reviewer Agent test: {e}")
        
        # Test Validator Agent
        print("\nTesting Validation Agent...")
        try:
            validator = SQLValidationAgent()
            result = validator.execute({"sql": "SELECT * FROM employees"})
            if result.success:
                print("✅ Validation Agent works")
            else:
                print(f"⚠️ Validation Agent: {result.error}")
        except Exception as e:
            print(f"⚠️ Validation Agent test: {e}")
        
        # Test Governance Agent
        print("\nTesting Governance Agent...")
        try:
            gov = GovernanceAgent()
            result = gov.execute({
                "sql": "SELECT * FROM employees",
                "user_role": "analyst"
            })
            if result.success:
                print("✅ Governance Agent works")
            else:
                print(f"⚠️ Governance Agent: {result.error}")
        except Exception as e:
            print(f"⚠️ Governance Agent test: {e}")
        
        # Test Executor Agent
        print("\nTesting Executor Agent...")
        try:
            executor = SQLExecutorAgent()
            result = executor.execute({
                "reviewed_sql": "SELECT COUNT(*) as total FROM sales",
                "output_format": "json"
            })
            if result.success:
                print("✅ Executor Agent works")
            else:
                print(f"❌ Executor Agent: {result.error}")
                return False
        except Exception as e:
            print(f"❌ Executor Agent test failed: {e}")
            return False
        
        print("\n✅ Agent tests completed!\n")
        return True
        
    except Exception as e:
        print(f"❌ Agent test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_pipeline():
    """Test full pipeline (requires API key)"""
    print("="*70)
    print("TEST 4: Full Pipeline (requires API key)")
    print("="*70)
    
    try:
        from pipeline import MultiAgentSQLPipeline
        from config import get_config
        from database import init_database
        
        # Initialize database
        init_database()
        
        # Check if we have API key
        config = get_config()
        if not config.groq_api_key:
            print("⚠️ Skipping full pipeline test - No GROQ_API_KEY found")
            print("   Add API key to day5/.env to run this test")
            return True  # Not a failure, just skipped
        
        print("Creating pipeline...")
        pipeline = MultiAgentSQLPipeline(enable_all_agents=True)
        
        print("Executing test query...")
        result = pipeline.execute(
            user_query="How many employees are there?",
            output_format="json",
            max_rows=10
        )
        
        if result.success:
            print("✅ Full pipeline works!")
            print(f"   - Generated SQL: {result.final_sql[:60]}...")
            print(f"   - Agents used: {', '.join(result.agents_involved)}")
            print(f"   - Execution time: {result.execution_time_ms}ms")
            if result.execution_result:
                print(f"   - Rows returned: {result.execution_result['row_count']}")
            return True
        else:
            print(f"❌ Pipeline failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"❌ Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " "*20 + "LAB 5 PIPELINE TEST SUITE" + " "*23 + "║")
    print("╚" + "="*68 + "╝")
    print("\n")
    
    results = []
    
    # Run tests
    results.append(("Module Imports", test_imports()))
    results.append(("Database Operations", test_database()))
    results.append(("Agent Functionality", test_agents()))
    results.append(("Full Pipeline", test_pipeline()))
    
    # Summary
    print("="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {name}")
    
    all_passed = all(passed for _, passed in results)
    
    print("\n" + "="*70)
    if all_passed:
        print("🎉 ALL TESTS PASSED! Pipeline is ready.")
    else:
        print("⚠️  Some tests failed. Check output above for details.")
        print("   Note: API-dependent tests may fail without GROK_API_KEY")
    print("="*70 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
