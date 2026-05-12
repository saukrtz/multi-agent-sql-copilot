#!/usr/bin/env python3
"""
Base Agent - Lab 5 Multi-Agent SQL Pipeline
Abstract base class for all agents with common functionality
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


logger = logging.getLogger(__name__)


@dataclass
class AgentResult:
    """Standard result structure for all agents"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseAgent(ABC):
    """
    Abstract base class for all SQL pipeline agents
    
    Provides:
    - Common logging infrastructure
    - Result standardization
    - Error handling patterns
    - Metrics tracking
    """
    
    def __init__(self, name: str, role: str, goal: str):
        self.name = name
        self.role = role
        self.goal = goal
        self.logger = logging.getLogger(f"agent.{name}")
        
        # Metrics
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        
        self.logger.info(f"Agent '{name}' initialized - Role: {role}")
    
    @abstractmethod
    def execute(self, context: Dict[str, Any]) -> AgentResult:
        """
        Execute agent-specific logic
        
        Args:
            context: Dictionary containing input data and previous agent outputs
            
        Returns:
            AgentResult with standardized output
        """
        pass
    
    def _log_execution(self, context: Dict[str, Any]) -> None:
        """Log execution start"""
        self.total_calls += 1
        self.logger.info(f"Executing {self.name} - Call #{self.total_calls}")
        self.logger.debug(f"Context keys: {list(context.keys())}")
    
    def _log_success(self, result: AgentResult) -> None:
        """Log successful execution"""
        self.successful_calls += 1
        self.logger.info(f"{self.name} completed successfully")
    
    def _log_failure(self, error: str) -> None:
        """Log failed execution"""
        self.failed_calls += 1
        self.logger.error(f"{self.name} failed: {error}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics"""
        success_rate = 0.0
        if self.total_calls > 0:
            success_rate = (self.successful_calls / self.total_calls) * 100
            
        return {
            "agent_name": self.name,
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "success_rate": f"{success_rate:.1f}%"
        }
    
    def create_success_result(
        self,
        data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        """Create standardized success result"""
        result = AgentResult(
            success=True,
            data=data,
            error=None,
            metadata=metadata or {}
        )
        self._log_success(result)
        return result
    
    def create_failure_result(
        self,
        error: str,
        partial_data: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        """Create standardized failure result"""
        self._log_failure(error)
        return AgentResult(
            success=False,
            data=partial_data or {},
            error=error,
            metadata={"status": "failed"}
        )
