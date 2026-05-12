#!/usr/bin/env python3
"""
Stub module for CrewAI - provides compatibility without full installation
This allows the code to run even if crewai is not installed
"""

import logging

logger = logging.getLogger(__name__)

try:
    # Try to import real crewai
    from crewai import Agent, Task, Crew, Process
    logger.info("CrewAI imported successfully")
except ImportError:
    logger.warning("CrewAI not installed, using stub implementation")
    
    # Create stub classes
    class Agent:
        """Stub Agent class"""
        def __init__(self, role, goal, backstory=None, verbose=False, allow_delegation=True, llm=None):
            self.role = role
            self.goal = goal
            self.backstory = backstory
            self.verbose = verbose
            self.allow_delegation = allow_delegation
            self.llm = llm
    
    class Task:
        """Stub Task class"""
        def __init__(self, description, expected_output, agent=None):
            self.description = description
            self.expected_output = expected_output
            self.agent = agent
    
    class Crew:
        """Stub Crew class"""
        def __init__(self, agents=None, tasks=None, process=None, verbose=False):
            self.agents = agents or []
            self.tasks = tasks or []
            self.process = process
            self.verbose = verbose
        
        def kickoff(self):
            """Stub kickoff method"""
            return {"status": "stub", "message": "CrewAI not installed"}
    
    class Process:
        """Stub Process class"""
        sequential = "sequential"
        hierarchical = "hierarchical"

    class LLM:
        """Stub LLM class"""
        def __init__(self, model, temperature=0.1):
            self.model = model
            self.temperature = temperature
