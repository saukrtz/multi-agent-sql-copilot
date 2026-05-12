#!/usr/bin/env python3
"""
Database Module - Lab 5 Multi-Agent SQL Pipeline
SQLite database setup with sample e-commerce data
Features: Schema introspection, query execution with safety checks
"""

import logging
import re
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from contextlib import contextmanager
import pandas as pd

from config import get_config


logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    SQLite database manager with safety controls
    
    Features:
    - Schema introspection for LLM context
    - Read-only mode enforcement
    - Query result formatting
    - Transaction management
    """
    
    # Dangerous SQL patterns (for governance)
    DANGEROUS_PATTERNS = [
        r'DROP\s+TABLE',
        r'DROP\s+DATABASE',
        r'DELETE\s+FROM\s+\w+\s*;?$',  # DELETE without WHERE
        r'TRUNCATE\s+TABLE',
        r'ALTER\s+TABLE\s+\w+\s+DROP',
        r'EXEC\s*\(',
        r'xp_cmdshell',
    ]
    
    # Allowed query types
    SAFE_QUERY_PREFIXES = ['SELECT', 'WITH', 'EXPLAIN', 'PRAGMA']
    
    def __init__(self, db_path: Optional[str] = None):
        self.config = get_config()
        self.db_path = db_path or self.config.db_path
        self.read_only_mode = self.config.read_only_mode
        
        # Ensure data directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"DatabaseManager initialized: {self.db_path}")
        logger.info(f"Read-only mode: {self.read_only_mode}")
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            yield conn
        finally:
            if conn:
                conn.close()
    
    def initialize_schema(self) -> None:
        """Initialize database with sample e-commerce schema"""
        schema_sql = """
        -- Regions table
        CREATE TABLE IF NOT EXISTS regions (
            region_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_name TEXT NOT NULL UNIQUE,
            country TEXT NOT NULL,
            manager_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Departments table
        CREATE TABLE IF NOT EXISTS departments (
            dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_name TEXT NOT NULL UNIQUE,
            region_id INTEGER,
            budget REAL DEFAULT 0.0,
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        );
        
        -- Employees table
        CREATE TABLE IF NOT EXISTS employees (
            employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE,
            hire_date DATE NOT NULL,
            dept_id INTEGER,
            salary REAL,
            manager_id INTEGER,
            is_active BOOLEAN DEFAULT 1,
            FOREIGN KEY (dept_id) REFERENCES departments(dept_id),
            FOREIGN KEY (manager_id) REFERENCES employees(employee_id)
        );
        
        -- Products table
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL,
            stock_quantity INTEGER DEFAULT 0,
            supplier TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Sales table (fact table)
        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date DATE NOT NULL,
            employee_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            discount_pct REAL DEFAULT 0.0,
            total_amount REAL,
            region_id INTEGER,
            FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id),
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        );
        
        -- Create indexes for performance
        CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
        CREATE INDEX IF NOT EXISTS idx_sales_region ON sales(region_id);
        CREATE INDEX IF NOT EXISTS idx_sales_employee ON sales(employee_id);
        CREATE INDEX IF NOT EXISTS idx_sales_product ON sales(product_id);
        CREATE INDEX IF NOT EXISTS idx_employees_dept ON employees(dept_id);
        """
        
        with self.get_connection() as conn:
            conn.executescript(schema_sql)
            conn.commit()
            
        logger.info("Database schema initialized successfully")
    
    def load_sample_data(self) -> None:
        """Load sample data for testing"""
        sample_data = {
            "regions": [
                (1, 'North America', 'USA', 'John Smith'),
                (2, 'Europe', 'UK', 'Emma Wilson'),
                (3, 'Asia Pacific', 'Singapore', 'David Chen'),
                (4, 'South America', 'Brazil', 'Maria Silva'),
            ],
            "departments": [
                (1, 'Sales', 1, 500000.0),
                (2, 'Marketing', 1, 300000.0),
                (3, 'Engineering', 2, 800000.0),
                (4, 'Support', 3, 200000.0),
                (5, 'HR', 1, 150000.0),
            ],
            "employees": [
                (1, 'Alice', 'Johnson', 'alice.j@company.com', '2020-01-15', 1, 85000.0, None, 1),
                (2, 'Bob', 'Smith', 'bob.s@company.com', '2019-03-20', 1, 75000.0, 1, 1),
                (3, 'Carol', 'Williams', 'carol.w@company.com', '2021-06-10', 2, 70000.0, 1, 1),
                (4, 'David', 'Brown', 'david.b@company.com', '2018-11-05', 3, 95000.0, None, 1),
                (5, 'Eve', 'Davis', 'eve.d@company.com', '2022-02-14', 3, 80000.0, 4, 1),
                (6, 'Frank', 'Miller', 'frank.m@company.com', '2020-08-22', 4, 65000.0, 4, 1),
                (7, 'Grace', 'Wilson', 'grace.w@company.com', '2021-04-30', 5, 60000.0, 1, 1),
            ],
            "products": [
                (1, 'Laptop Pro', 'Electronics', 1200.0, 800.0, 50, 'TechCorp'),
                (2, 'Wireless Mouse', 'Electronics', 25.0, 15.0, 200, 'TechCorp'),
                (3, 'Office Chair', 'Furniture', 350.0, 200.0, 30, 'ComfortSeating'),
                (4, 'Standing Desk', 'Furniture', 600.0, 400.0, 20, 'ComfortSeating'),
                (5, 'Notebook Set', 'Stationery', 15.0, 8.0, 500, 'PaperMills'),
                (6, 'Webcam HD', 'Electronics', 80.0, 50.0, 100, 'TechCorp'),
                (7, 'Conference Speaker', 'Electronics', 150.0, 90.0, 40, 'AudioTech'),
            ],
            "sales": [
                (1, '2024-01-15', 1, 1, 2, 1200.0, 0.0, 2400.0, 1),
                (2, '2024-01-16', 2, 3, 5, 350.0, 0.1, 1575.0, 1),
                (3, '2024-01-17', 3, 2, 10, 25.0, 0.0, 250.0, 1),
                (4, '2024-01-18', 1, 1, 1, 1200.0, 0.05, 1140.0, 1),
                (5, '2024-01-20', 4, 4, 3, 600.0, 0.0, 1800.0, 2),
                (6, '2024-01-21', 5, 6, 8, 80.0, 0.15, 544.0, 2),
                (7, '2024-01-22', 2, 7, 4, 150.0, 0.0, 600.0, 2),
                (8, '2024-01-25', 6, 3, 2, 350.0, 0.0, 700.0, 3),
                (9, '2024-01-26', 7, 5, 20, 15.0, 0.0, 300.0, 3),
                (10, '2024-01-28', 4, 1, 1, 1200.0, 0.0, 1200.0, 3),
                (11, '2024-02-01', 1, 2, 15, 25.0, 0.0, 375.0, 1),
                (12, '2024-02-03', 3, 6, 5, 80.0, 0.1, 360.0, 1),
                (13, '2024-02-05', 2, 4, 2, 600.0, 0.0, 1200.0, 2),
                (14, '2024-02-10', 5, 7, 6, 150.0, 0.05, 855.0, 2),
                (15, '2024-02-12', 6, 1, 3, 1200.0, 0.1, 3240.0, 3),
            ]
        }
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Insert data with explicit column names to handle defaults
            insert_statements = {
                "regions": "INSERT INTO regions (region_id, region_name, country, manager_name) VALUES (?, ?, ?, ?)",
                "departments": "INSERT INTO departments (dept_id, dept_name, region_id, budget) VALUES (?, ?, ?, ?)",
                "employees": "INSERT INTO employees (employee_id, first_name, last_name, email, hire_date, dept_id, salary, manager_id, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                "products": "INSERT INTO products (product_id, product_name, category, price, cost, stock_quantity, supplier) VALUES (?, ?, ?, ?, ?, ?, ?)",
                "sales": "INSERT INTO sales (sale_id, sale_date, employee_id, product_id, quantity, unit_price, discount_pct, total_amount, region_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
            }
            
            for table, rows in sample_data.items():
                if not rows:
                    continue
                    
                # Clear existing data
                cursor.execute(f"DELETE FROM {table}")
                
                # Insert rows with explicit columns
                if table in insert_statements:
                    cursor.executemany(insert_statements[table], rows)
                else:
                    # Fallback to original method
                    placeholders = ','.join(['?' for _ in rows[0]])
                    cursor.executemany(
                        f"INSERT INTO {table} VALUES ({placeholders})",
                        rows
                    )
                
                logger.info(f"Loaded {len(rows)} rows into {table}")
            
            conn.commit()
            
        logger.info("Sample data loaded successfully")
    
    def get_schema_context(self) -> str:
        """
        Generate schema description for LLM context
        
        Returns:
            String containing table structures and sample data
        """
        schema_parts = []
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            for (table_name,) in tables:
                if table_name.startswith('sqlite_'):
                    continue
                    
                # Get columns
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                
                # Get foreign keys
                cursor.execute(f"PRAGMA foreign_key_list({table_name})")
                foreign_keys = cursor.fetchall()
                
                # Get sample data
                cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
                sample = cursor.fetchall()
                
                # Build table description
                table_desc = f"\nTable: {table_name}\n"
                table_desc += "Columns:\n"
                for col in columns:
                    col_id, name, dtype, not_null, default_val, pk = col
                    pk_str = " (PK)" if pk else ""
                    fk_info = ""
                    for fk in foreign_keys:
                        if fk[3] == name:  # column name matches
                            fk_info = f" (FK -> {fk[2]}.{fk[4]})"
                    
                    table_desc += f"  - {name}: {dtype}{pk_str}{fk_info}\n"
                
                # Add sample data
                if sample:
                    table_desc += "\nSample Data:\n"
                    col_names = [desc[0] for desc in cursor.description]
                    for row in sample:
                        row_dict = dict(zip(col_names, row))
                        table_desc += f"  {row_dict}\n"
                
                schema_parts.append(table_desc)
        
        return "\n".join(schema_parts)
    
    def validate_query(self, sql: str) -> Tuple[bool, str]:
        """
        Validate SQL query for safety
        
        Args:
            sql: SQL query to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        sql_upper = sql.strip().upper()
        
        # Check for dangerous patterns
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, sql, re.IGNORECASE):
                return False, f"Query contains dangerous pattern: {pattern}"
        
        # In read-only mode, only allow safe queries
        if self.read_only_mode:
            is_safe = any(
                sql_upper.startswith(prefix)
                for prefix in self.SAFE_QUERY_PREFIXES
            )
            if not is_safe:
                allowed = ", ".join(self.SAFE_QUERY_PREFIXES)
                return False, f"Read-only mode: Only {allowed} queries allowed"
        
        return True, "Query validated successfully"
    
    def execute_query(
        self,
        sql: str,
        params: Optional[Tuple] = None
    ) -> Dict[str, Any]:
        """
        Execute SQL query with safety checks
        
        Args:
            sql: SQL query to execute
            params: Query parameters (for parameterized queries)
            
        Returns:
            Dict with results, columns, row count, and execution metadata
        """
        # Validate query
        is_valid, message = self.validate_query(sql)
        if not is_valid:
            logger.warning(f"Query validation failed: {message}")
            return {
                "success": False,
                "error": message,
                "sql": sql,
                "rows": [],
                "columns": [],
                "row_count": 0
            }
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Execute with optional parameters
                if params:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
                
                # Fetch results
                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                
                # Convert to list of dicts
                results = [dict(row) for row in rows]
                
                logger.info(f"Query executed successfully: {len(results)} rows returned")
                
                return {
                    "success": True,
                    "sql": sql,
                    "rows": results,
                    "columns": columns,
                    "row_count": len(results),
                    "error": None
                }
                
        except sqlite3.Error as e:
            logger.error(f"Query execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "sql": sql,
                "rows": [],
                "columns": [],
                "row_count": 0
            }
    
    def execute_to_dataframe(self, sql: str) -> pd.DataFrame:
        """Execute query and return as pandas DataFrame"""
        result = self.execute_query(sql)
        
        if not result["success"]:
            raise Exception(f"Query failed: {result['error']}")
        
        return pd.DataFrame(result["rows"])


# Singleton instance
_db_manager: Optional[DatabaseManager] = None


def get_database() -> DatabaseManager:
    """Get or create singleton database manager"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def init_database() -> DatabaseManager:
    """Initialize database with schema and sample data"""
    db = get_database()
    db.initialize_schema()
    db.load_sample_data()
    return db


if __name__ == "__main__":
    # Initialize database
    print("Initializing database...")
    db = init_database()
    
    # Show schema
    print("\n=== DATABASE SCHEMA ===")
    print(db.get_schema_context())
    
    # Test query
    print("\n=== TEST QUERY ===")
    result = db.execute_query(
        "SELECT r.region_name, COUNT(s.sale_id) as sales_count, SUM(s.total_amount) as revenue "
        "FROM sales s JOIN regions r ON s.region_id = r.region_id "
        "GROUP BY r.region_name ORDER BY revenue DESC"
    )
    
    if result["success"]:
        df = pd.DataFrame(result["rows"])
        print(df.to_string(index=False))
    else:
        print(f"Error: {result['error']}")
