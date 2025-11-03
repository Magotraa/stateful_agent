import asyncio
import json
from typing import Any, Dict, List, Optional, Callable, Awaitable, Union
from datetime import datetime
from langchain.llms import OpenAI
from storage.redis_memory import RedisMemory, StateValidationError

class LangChainAgent:
    """Stateful LangChain agent with conversation history and state management.
    
    Features:
    - Persistent state using Redis
    - Full conversation history
    - State versioning and validation
    - Asynchronous operation
    """
    
    def __init__(self, name: str = "langchain_agent", memory: Optional[RedisMemory] = None):
        """Initialize the agent with a name and optional memory instance.
        
        Args:
            name: Unique identifier for this agent
            memory: Optional RedisMemory instance (creates new one if None)
        """
        self.name = name
        self.llm = OpenAI(temperature=0)
        self.memory = memory or RedisMemory()
        self._initialize_state()
    
    def _initialize_state(self) -> None:
        """Initialize or validate the agent's state."""
        try:
            state = self.memory.load(self.name)
            # Ensure required state structure exists
            if 'conversation' not in state:
                state['conversation'] = []
            if 'state' not in state:
                state['state'] = {}
            self.memory.save(self.name, state)
        except StateValidationError as e:
            # If state is corrupted, reset it
            self.memory.clear_state(self.name)
            self._initialize_state()
    
    async def step(
        self, 
        inputs: Dict[str, Any], 
        progress_callback: Optional[Callable[[str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Process a single step of the agent's operation.
        
        Args:
            inputs: Dictionary containing input data including 'task' key
            progress_callback: Optional async callback for progress updates
            
        Returns:
            Dictionary containing the agent's response and metadata
        """
        # Load state with retry logic
        state = await self._load_safe_state()
        
        # Get task and update state
        task = inputs.get("task", "no task specified")
        state['state']['last_task'] = task
        state['state']['last_activity'] = datetime.utcnow().isoformat()
        
        # Add user message to conversation
        user_message = {
            'role': 'user',
            'content': task,
            'timestamp': datetime.utcnow().isoformat()
        }
        state['conversation'].append(user_message)
        
        # Notify progress
        if progress_callback:
            await progress_callback(f"{self.name} processing task: {task[:50]}...")
        
        try:
            # Generate response (using dummy response for offline testing)
            response = await self._generate_response(task, state)
            
            # Add assistant response to conversation
            assistant_message = {
                'role': 'assistant',
                'content': response,
                'timestamp': datetime.utcnow().isoformat()
            }
            state['conversation'].append(assistant_message)
            
            # Save updated state
            await self._save_safe_state(state)
            
            # Log the interaction
            self.memory.append_to_history(
                self.name,
                'agent_interaction',
                {'task': task, 'response_length': len(response)}
            )
            
            if progress_callback:
                await progress_callback(f"{self.name} completed task")
                
            return {
                'agent': self.name,
                'output': response,
                'state': state['state'],
                'conversation_id': state['_meta'].get('key', '')
            }
            
        except Exception as e:
            error_msg = f"Error in agent step: {str(e)}"
            if progress_callback:
                await progress_callback(f"Error: {error_msg}")
            raise RuntimeError(error_msg) from e
    
    async def _generate_response(self, task: str, state: Dict[str, Any]) -> str:
        """Generate a response for the given task and state.
        
        This is a placeholder that should be overridden in subclasses.
        For production, replace with actual LLM call.
        """
        # Dummy implementation - replace with actual LLM call
        context = {
            'task': task,
            'history_length': len(state.get('conversation', [])),
            'state_keys': list(state.get('state', {}).keys())
        }
        
        # In a real implementation, you would call self.llm.generate()
        # response = await self.llm.generate(prompt=task, context=context)
        
        # For now, return a simulated response
        return f"Processed task: {task}. Context: {json.dumps(context, indent=2)}"
    
    async def get_conversation_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Retrieve conversation history.
        
        Args:
            limit: Maximum number of messages to return
            
        Returns:
            List of message dictionaries, most recent first
        """
        state = await self._load_safe_state()
        return state.get('conversation', [])[-limit:]
    
    async def update_state(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update the agent's state with new values.
        
        Args:
            updates: Dictionary of state updates
            
        Returns:
            The updated state
        """
        state = await self._load_safe_state()
        state['state'].update(updates)
        state['state']['last_updated'] = datetime.utcnow().isoformat()
        await self._save_safe_state(state)
        return state['state']
    
    async def _load_safe_state(self) -> Dict[str, Any]:
        """Safely load state with error handling."""
        try:
            return self.memory.load(self.name)
        except Exception as e:
            # If loading fails, initialize a new state
            self.memory.clear_state(self.name)
            self._initialize_state()
            return self.memory.load(self.name)
    
    async def _save_safe_state(self, state: Dict[str, Any]) -> None:
        """Safely save state with error handling."""
        try:
            self.memory.save(self.name, state)
        except Exception as e:
            # Log the error but don't crash
            print(f"Error saving state: {str(e)}")
            # Try to preserve at least the conversation history
            try:
                self.memory.append_to_history(
                    self.name,
                    'state_save_error',
                    {'error': str(e), 'timestamp': datetime.utcnow().isoformat()}
                )
            except:
                pass  # If we can't save the error, just continue
    
    def clear_state(self) -> None:
        """Clear the agent's state and conversation history."""
        self.memory.clear_state(self.name)
        self._initialize_state()
    
    def get_state_summary(self) -> Dict[str, Any]:
        """Get a summary of the agent's current state."""
        state = self.memory.load(self.name)
        return {
            'agent': self.name,
            'conversation_length': len(state.get('conversation', [])),
            'last_updated': state.get('_meta', {}).get('last_updated'),
            'state_keys': list(state.get('state', {}).keys())
        }