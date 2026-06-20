import logging
import asyncio

logger = logging.getLogger("adk_fallback")

class Agent:
    """Fallback implementation of google.adk.Agent."""
    
    def __init__(self, name: str, description: str = "", tools: list = None, instruction: str = "", model: str = ""):
        self.name = name
        self.description = description
        self.tools = tools or []
        self.instruction = instruction
        self.model = model
        
    async def run(self, state: dict) -> dict:
        logger.info(f"Agent {self.name} running with state: {state}")
        # Default behavior: run all registered tools sequentially or pass state
        return state

class SequentialAgent:
    """Fallback implementation of google.adk.SequentialAgent."""
    
    def __init__(self, name: str, description: str = "", agents: list = None, sub_agents: list = None):
        self.name = name
        self.description = description
        self.agents = agents or sub_agents or []
        
    async def run(self, state: dict) -> dict:
        logger.info(f"SequentialAgent {self.name} starting pipeline with {len(self.agents)} agents.")
        current_state = state.copy()
        
        for agent in self.agents:
            logger.info(f"Executing step: {agent.name}")
            if hasattr(agent, "run") and callable(agent.run):
                current_state = await agent.run(current_state)
            else:
                logger.warning(f"Agent {agent.name} does not have a callable run method.")
                
        return current_state
