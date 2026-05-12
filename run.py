#!/usr/bin/env python3
"""
CLI Runner - Lab 5 Multi-Agent SQL Pipeline
Command-line interface for running the multi-agent SQL pipeline
"""

import argparse
import json
import sys
import logging
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from pipeline import MultiAgentSQLPipeline, run_pipeline
from database import init_database
from config import get_config


def setup_logging(verbose: bool = False):
    """Configure logging"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def print_banner():
    """Print welcome banner"""
    print("""
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║       🤖 Multi-Agent SQL Pipeline - Lab 5 (CrewAI Edition)           ║
║                                                                      ║
║   SQL Generator → Reviewer → Validator → Governance → Executor       ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
    """)


def print_result(result: dict, format_type: str = "pretty"):
    """Print pipeline result in specified format"""
    
    if format_type == "json":
        print(json.dumps(result, indent=2, default=str))
        return
    
    # Pretty print
    print("\n" + "="*70)
    print("RESULT SUMMARY")
    print("="*70)
    
    success = result.get("success", False)
    status_icon = "✅" if success else "❌"
    print(f"{status_icon} Status: {'SUCCESS' if success else 'FAILED'}")
    
    print(f"\n📝 Original Query: {result.get('user_query', 'N/A')}")
    
    if result.get('error'):
        print(f"\n❌ Error: {result['error']}")
    
    if result.get('final_sql'):
        print(f"\n🔍 Final SQL:")
        print(f"```sql")
        print(result['final_sql'])
        print("```")
    
    if result.get('execution_result'):
        exec_result = result['execution_result']
        print(f"\n📊 Execution Results:")
        print(f"   - Rows returned: {exec_result.get('row_count', 0)}")
        print(f"   - Execution time: {exec_result.get('execution_time_ms', 0)}ms")
        
        if exec_result.get('formatted_output'):
            print(f"\n📋 Output:")
            print(exec_result['formatted_output'])
    
    print(f"\n⏱️  Total Pipeline Time: {result.get('execution_time_ms', 0)}ms")
    print(f"🤖 Agents Involved: {', '.join(result.get('agents_involved', []))}")
    
    print("\n" + "="*70)


def interactive_mode(pipeline: MultiAgentSQLPipeline):
    """Run interactive mode"""
    print("\n🎯 Interactive Mode - Enter natural language queries")
    print("Type 'quit', 'exit', or press Ctrl+C to exit")
    print("="*70)
    
    while True:
        try:
            print("\n> ", end="")
            user_input = input().strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!")
                break
            
            if not user_input:
                continue
            
            print("\n⏳ Processing...")
            result = pipeline.execute(user_input, output_format="table")
            print_result(result.to_dict(), "pretty")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Multi-Agent SQL Pipeline - Lab 5",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode
  python run.py --interactive
  
  # Single query
  python run.py --query "Show total sales by region"
  
  # With specific output format
  python run.py --query "List employees" --format markdown
  
  # With verbose logging
  python run.py --query "Top products" --verbose
  
  # JSON output
  python run.py --query "Department budgets" --output json
        """
    )
    
    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Natural language query to execute"
    )
    
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run in interactive mode"
    )
    
    parser.add_argument(
        "--format", "-f",
        choices=["json", "csv", "table", "markdown"],
        default="table",
        help="Output format for query results"
    )
    
    parser.add_argument(
        "--output", "-o",
        choices=["pretty", "json"],
        default="pretty",
        help="Result display format"
    )
    
    parser.add_argument(
        "--max-rows", "-m",
        type=int,
        default=100,
        help="Maximum rows to return"
    )
    
    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Initialize database with sample data"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--disable-governance",
        action="store_true",
        help="Disable validation and governance agents"
    )
    
    parser.add_argument(
        "--retry", "-r",
        type=int,
        default=1,
        help="Number of retry attempts (default: 1)"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    
    # Print banner
    print_banner()
    
    # Initialize database if requested or if first run
    if args.init_db or not Path("./data/sales_analytics.db").exists():
        print("📦 Initializing database with sample data...")
        init_database()
        print("✅ Database initialized\n")
    
    # Create pipeline
    enable_agents = not args.disable_governance
    pipeline = MultiAgentSQLPipeline(enable_all_agents=enable_agents)
    
    # Interactive mode
    if args.interactive:
        interactive_mode(pipeline)
        return
    
    # Single query mode
    if args.query:
        print(f"📝 Query: {args.query}")
        print(f"⚙️  Settings: format={args.format}, max_rows={args.max_rows}")
        print("⏳ Processing...\n")
        
        if args.retry > 1:
            result = pipeline.execute_with_retry(
                user_query=args.query,
                output_format=args.format,
                max_rows=args.max_rows,
                max_retries=args.retry
            )
        else:
            result = pipeline.execute(
                user_query=args.query,
                output_format=args.format,
                max_rows=args.max_rows
            )
        
        print_result(result.to_dict(), args.output)
        
        # Exit with appropriate code
        sys.exit(0 if result.success else 1)
    
    # No arguments - show help
    parser.print_help()
    print("\n💡 Tip: Use --interactive for an interactive session")


if __name__ == "__main__":
    main()
