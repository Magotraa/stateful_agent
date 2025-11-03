import asyncio
from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from langgraph.graph import Graph, END
from agents.langchain_agent import LangChainAgent
from agents.autogen_coder_agent import get_coder
from agents.autogen_reviewer_agent import get_reviewer
from storage.redis_memory import RedisMemory

console = Console()

class LangGraphOrchestrator:
    """Orchestrates stateful agents using LangGraph with persistent state management.
    
    Features:
    - Manages agent lifecycle and state
    - Handles task distribution
    - Maintains conversation history
    - Provides progress updates
    """
    
    def __init__(self, redis_config: Optional[Dict[str, Any]] = None):
        """Initialize the orchestrator with Redis-based state management.
        
        Args:
            redis_config: Optional Redis configuration dictionary
        """
        self.redis = RedisMemory(**(redis_config or {}))
        self.graph = Graph()
        
        # Initialize agents with shared memory
        self.agent = LangChainAgent("main_agent", memory=self.redis)
        self.coder = get_coder()
        self.reviewer = get_reviewer()
        
        # Set up the workflow
        self._setup_workflow()
    
    def _setup_workflow(self) -> None:
        """Set up the LangGraph workflow with nodes and edges."""
        # Define nodes
        self.graph.add_node("analyze", self._analyze_task)
        self.graph.add_node("generate_code", self._generate_code)
        self.graph.add_node("review_code", self._review_code)
        self.graph.add_node("finalize", self._finalize)
        
        # Define edges
        self.graph.add_edge("analyze", "generate_code")
        self.graph.add_edge("generate_code", "review_code")
        self.graph.add_edge("review_code", "finalize")
        self.graph.add_edge("finalize", END)
        
        # Set entry point
        self.graph.set_entry_point("analyze")
    
    async def run(self, task: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Run the orchestration workflow for a given task.
        
        Args:
            task: The task to process
            session_id: Optional session ID for state persistence
            
        Returns:
            Dictionary containing the final result and metadata
        """
        # Generate a session ID if not provided
        session_id = session_id or f"session_{int(datetime.utcnow().timestamp())}"
        
        console.rule(f"[bold blue]🚀 LangGraph Orchestration Started - Session: {session_id}")
        
        # Initialize state for this session
        state = {
            'session_id': session_id,
            'task': task,
            'start_time': datetime.utcnow().isoformat(),
            'status': 'started',
            'results': {},
            'errors': []
        }
        
        try:
            # Run the workflow
            app = self.graph.compile()
            
            # Progress callback for rich console output
            async def progress_callback(msg: str) -> None:
                timestamp = datetime.now().strftime("%H:%M:%S")
                console.log(f"[{timestamp}] {msg}")
            
            # Execute the workflow
            state['status'] = 'processing'
            result = await app.ainvoke(
                {
                    'task': task,
                    'session_id': session_id,
                    'progress_callback': progress_callback,
                    'start_time': state['start_time']
                }
            )
            
            state.update({
                'status': 'completed',
                'end_time': datetime.utcnow().isoformat(),
                'results': result
            })
            
            # Log completion
            duration = (datetime.fromisoformat(state['end_time']) - 
                       datetime.fromisoformat(state['start_time'])).total_seconds()
            console.rule(f"[green]✅ Orchestration Completed in {duration:.2f}s")
            
            return state
            
        except Exception as e:
            state.update({
                'status': 'failed',
                'end_time': datetime.utcnow().isoformat(),
                'errors': [str(e)]
            })
            console.rule(f"[red]❌ Orchestration Failed: {str(e)}")
            raise
    
    async def _analyze_task(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the task using the LangChain agent."""
        progress = state.get('progress_callback')
        if progress:
            await progress("🔍 Analyzing task...")
        
        # Use the LangChain agent to analyze the task
        result = await self.agent.step(
            {"task": f"Analyze this task and break it down into steps: {state['task']}"},
            progress_callback=progress
        )
        
        # Update state with analysis
        state['analysis'] = result.get('output', 'No analysis available')
        
        if progress:
            await progress(f"📝 Analysis complete: {state['analysis'][:100]}...")
        
        return state
    
    async def _generate_code(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate code for the task."""
        progress = state.get('progress_callback')
        if progress:
            await progress("💻 Generating code...")
        
        # In a real implementation, this would use the coder agent
        # For now, we'll simulate this step
        state['generated_code'] = {
            'status': 'simulated',
            'output': f"# Simulated code for: {state['task']}"
        }
        
        if progress:
            await progress("✅ Code generation complete")
        
        return state
    
    async def _review_code(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Review the generated code."""
        progress = state.get('progress_callback')
        if progress:
            await progress("🔍 Reviewing code...")
        
        # In a real implementation, this would use the reviewer agent
        # For now, we'll simulate this step
        state['code_review'] = {
            'status': 'simulated',
            'feedback': 'Code looks good! (simulated review)',
            'suggestions': []
        }
        
        if progress:
            await progress("✅ Code review complete")
        
        return state
    
    async def _finalize(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Finalize the workflow and prepare results."""
        progress = state.get('progress_callback')
        if progress:
            await progress("🏁 Finalizing results...")
        
        # Prepare final result
        result = {
            'session_id': state.get('session_id'),
            'task': state.get('task'),
            'status': 'completed',
            'analysis': state.get('analysis'),
            'generated_code': state.get('generated_code', {}).get('output'),
            'review_feedback': state.get('code_review', {}).get('feedback'),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if progress:
            await self._display_results(result, progress)
        
        return result
    
    async def _display_results(self, result: Dict[str, Any], progress: Callable) -> None:
        """Display the results in a formatted way."""
        # Create a table for the results
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Component", style="cyan")
        table.add_column("Status", style="green")
        
        table.add_row("Task", result['task'])
        table.add_row("Analysis", result['analysis'][:100] + '...')
        table.add_row("Code Generation", "✅ Completed" if result['generated_code'] else "❌ Failed")
        table.add_row("Code Review", result['review_feedback'])
        
        # Display the table
        console.print(Panel.fit(
            table,
            title=f"[bold]Results for Session: {result['session_id']}",
            border_style="green"
        ))
        
        await progress("✨ Results displayed")