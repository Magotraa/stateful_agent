# 🚀 Stateful Multi-Agent POC

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![Redis](https://img.shields.io/badge/redis-6.0%2B-red)](https://redis.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A lightweight, production-ready framework for building stateful multi-agent systems with Redis persistence and concurrent processing.

A proof-of-concept implementation of a stateful multi-agent system using LangGraph, LangChain, and Redis for persistent state management.

## 🛠️ Tech Stack

### Core Technologies
- **Python**: 3.8+
- **Redis**: 6.0+ for state management and message brokering
- **LangChain**: For building and chaining language model applications
- **LangGraph**: For orchestrating multi-agent workflows
- **OpenAI API**: For language model capabilities

### Key Dependencies
```
langchain>=0.1.0
langgraph>=0.1.0
redis>=4.5.0
openai>=1.0.0
rich>=13.0.0
python-dotenv>=1.0.0
pytest>=7.0.0  # For testing
```

### Development Tools
- **Poetry**: For dependency management
- **Pytest**: For unit and integration testing
- **Black & isort**: For code formatting
- **Mypy**: For static type checking
- **Docker**: For containerization (optional)

## 💻 System Requirements

### Minimum Requirements
- **CPU**: 4 cores (8+ recommended for production)
- **RAM**: 8GB (16GB+ recommended for concurrent operations)
- **Storage**: 1GB free disk space (SSD recommended)
- **Network**: Stable internet connection for API calls

### Supported Platforms
- **Operating Systems**:
  - Ubuntu 20.04 LTS / 22.04 LTS
  - macOS 12+ (Intel/Apple Silicon)
  - Windows 10/11 (WSL2 recommended for better performance)

### Database Requirements
- **Redis Server**: [Download Redis](https://redis.io/download/)
  - Version: 6.0 or higher
  - Memory: At least 1GB allocated
  - Persistence: AOF (Append Only File) recommended for data durability

### Python Environment
- **Python**: 3.8 - 3.11 (3.11 recommended)
- **pip**: Latest stable version
- **Virtual Environment**: venv, conda, or pyenv

## 🌟 Key Concepts

- **Stateful Agents**: Maintain conversation context and task state across interactions
- **Distributed Processing**: Handle multiple concurrent operations with Redis-backed state management
- **Modular Architecture**: Easy to extend with new agent types and workflows
- **Persistence**: All agent states and conversation history are persisted in Redis

## 🚀 Quick Start

### Installation in 3 Steps

1. **Install Redis**
   ```bash
   # macOS
   brew install redis
   
   # Ubuntu/Debian
   sudo apt update && sudo apt install -y redis-server
   
   # Windows (using WSL2 recommended)
   # Follow: https://redis.io/docs/install/install-redis/install-redis-on-windows/
   ```

2. **Set up Python environment**
   ```bash
   # Clone the repository
   git clone https://github.com/yourusername/stateful_multiagent_poc.git
   cd stateful_multiagent_poc
   
   # Create and activate virtual environment
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   
   # Install dependencies
   pip install -r requirements.txt
   
   # Set your OpenAI API key
   echo "OPENAI_API_KEY=your-api-key-here" > .env
   ```

3. **Run the example**
   ```bash
   # Start Redis server (in a new terminal)
   redis-server &
   
   # Run the example
   python examples/basic_usage.py
   ```

## 🧩 Basic Usage Example

```python
from storage.redis_memory_clean import RedisMemory

# Initialize with default settings
memory = RedisMemory()

# Save state
state = {
    'conversation': [{'role': 'user', 'content': 'Hello, world!'}],
    'context': {'user_id': 123}
}
memory.save('session_123', state)

# Retrieve state
loaded_state = memory.load('session_123')
print(loaded_state)
```

## 🏗️ Implementation Details

### Core Components

1. **Agent System**
   - Stateful agents with persistent memory
   - Concurrent operation support
   - Automatic state recovery

2. **Storage Layer**
   - Redis for state persistence
   - Optimized for high-frequency reads/writes
   - Thread-safe operations with proper locking

3. **Orchestration**
   - LangGraph-based workflow management
   - Task distribution and coordination
   - Error handling and retries

### Architecture

```mermaid
graph TD
    A[Client Request] --> B[Orchestrator]
    B --> C[Agent 1]
    B --> D[Agent 2]
    B --> E[Agent N]
    C --> F[(Redis State)]
    D --> F
    E --> F
```

## 🚦 Execution Flow

1. **Initialization**
   - Load environment configuration
   - Initialize Redis connection
   - Set up agent registry

2. **Request Processing**
   - Parse input task
   - Create or load session state
   - Route to appropriate agent(s)

3. **State Management**
   - Automatic state persistence
   - Concurrent access control
   - State versioning and history

## 🔌 Prerequisites

Before proceeding with the setup, ensure you have the following installed:

1. **Development Tools**:
   - Git ([Download](https://git-scm.com/))
   - Python 3.8+ ([Download](https://www.python.org/downloads/))
   - Redis Server ([Download](https://redis.io/download))
   - (Optional) Docker ([Download](https://www.docker.com/products/docker-desktop/))

2. **API Keys**:
   - OpenAI API key ([Get API Key](https://platform.openai.com/account/api-keys))
   - (Optional) Redis Cloud account for managed Redis

3. **System Dependencies**:
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install -y build-essential python3-dev
   
   # macOS
   brew install python redis
   
   # Windows (Using WSL2 recommended)
   # Install WSL2 and Ubuntu from Microsoft Store
   ```

## 🛠️ Setup Instructions

### Prerequisites

- Python 3.8 or higher
- Redis server (latest stable version recommended)
- OpenAI API key
- Git (for version control)

### Environment Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd stateful_multiagent_poc
   ```

2. **Set up Python environment**:
   ```bash
   # Create and activate virtual environment
   python -m venv venv
   # Windows
   .\venv\Scripts\activate
   # Unix/macOS
   # source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   Create a `.env` file in the project root:
   ```env
   OPENAI_API_KEY=your-api-key-here
   REDIS_HOST=localhost
   REDIS_PORT=6379
   ```

5. **Start Redis server**:
   ```bash
   # Windows
   redis-server
   
   # Linux/macOS
   sudo service redis-server start
   ```

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd stateful_multiagent_poc
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate  # On Windows
   source venv/bin/activate  # On Unix/macOS
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. Set your OpenAI API key:
   ```bash
   # On Windows
   set OPENAI_API_KEY=your-api-key-here
   
   # On Unix/macOS
   export OPENAI_API_KEY=your-api-key-here
   ```

2. Ensure Redis server is running:
   ```bash
   # On Windows
   redis-server
   
   # On Linux/macOS
   sudo service redis-server start
   ```

## Usage

Run the main application:

```bash
python main.py "Your task description here"
```

### Command Line Options

- `--redis-host`: Redis server host (default: localhost)
- `--redis-port`: Redis server port (default: 6379)
- `--session-id`: Optional session ID for state persistence

Example with custom Redis configuration:
```bash
python main.py "Analyze this document" --redis-host localhost --redis-port 6379 --session-id my-session-123
```

## Project Structure

```
stateful_multiagent_poc/
├── agents/                # Agent implementations
├── orchestrator/          # Orchestration logic
├── storage/               # Storage backends (Redis)
├── tests/                 # Test suite
├── main.py               # Main application entry point
└── requirements.txt      # Project dependencies
```

## ✅ Expected Results

### Test Execution

1. **Unit Tests**
   ```bash
   pytest tests/ -v
   ```
   - Verifies individual components in isolation
   - Validates state management operations
   - Checks concurrent access patterns

2. **Integration Tests**
   ```bash
   pytest tests/test_integration.py -v
   ```
   - Tests end-to-end workflows
   - Validates Redis persistence
   - Verifies agent interactions

### Sample Output

```
✅ [PASS] test_concurrent_access (0.5s)
  ✓ Verifies concurrent state updates
  ✓ Validates lock acquisition/release
  ✓ Ensures data consistency

📊 Test Summary:
  - Total: 15
  - Passed: 15
  - Failed: 0
  - Coverage: 92%
```

### Logging

- Detailed logs in `logs/` directory
- Debug information for troubleshooting
- Performance metrics and timing

## 🛠️ Development Guide

### Adding New Agents

1. **Create Agent Class**
   ```python
   from agents.base_agent import BaseAgent
   
   class MyAgent(BaseAgent):
       def __init__(self, config):
           super().__init__(config)
           
       async def process(self, input_data):
           # Your agent logic here
           return {"result": "success"}
   ```

2. **Register Agent**
   ```python
   # In orchestrator/__init__.py
   from agents.my_agent import MyAgent
   
   AGENT_REGISTRY = {
       'my_agent': MyAgent,
       # ... other agents
   }
   ```

### Debugging Tips

1. **Enable Debug Logging**
   ```bash
   LOG_LEVEL=DEBUG python main.py
   ```

2. **Inspect Redis**
   ```bash
   redis-cli
   > KEYS *
   > GET <key>
   ```

3. **Performance Profiling**
   ```bash
   python -m cProfile -o profile.stats main.py
   ```

## 📈 Monitoring

### Key Metrics
- Request latency
- Memory usage
- Redis connection status
- Error rates

### Log Analysis
```bash
# View recent errors
grep ERROR logs/app.log

# Monitor in real-time
tail -f logs/app.log | grep -i warning\|error
```

## 📚 Additional Resources

### Example Projects

#### 1. Chat Application
```python
# examples/chat_app.py
from storage.redis_memory_clean import RedisMemory

class ChatAgent:
    def __init__(self):
        self.memory = RedisMemory()
    
    def process_message(self, session_id, message):
        # Load conversation history
        state = self.memory.load(session_id)
        
        # Update conversation
        state.setdefault('messages', []).append(message)
        
        # Save updated state
        self.memory.save(session_id, state)
        return state

# Usage
agent = ChatAgent()
agent.process_message('user1', {'role': 'user', 'content': 'Hello!'})
```

#### 2. Task Processing System
```python
# examples/task_processor.py
from concurrent.futures import ThreadPoolExecutor
from storage.redis_memory_clean import RedisMemory

class TaskProcessor:
    def __init__(self):
        self.memory = RedisMemory()
    
    def process_task(self, task_id, data):
        with self.memory.lock(f'task_{task_id}'):
            state = self.memory.load(task_id)
            # Process task here
            state['status'] = 'completed'
            state['result'] = f"Processed {data}"
            self.memory.save(task_id, state)
        return state

# Process tasks in parallel
def process_tasks():
    processor = TaskProcessor()
    with ThreadPoolExecutor() as executor:
        tasks = [('task1', 'data1'), ('task2', 'data2')]
        results = list(executor.map(lambda x: processor.process_task(*x), tasks))
    return results
```

## 🛠 Troubleshooting

### Common Issues

1. **Redis Connection Failed**
   ```bash
   # Check if Redis is running
   redis-cli ping
   # Should return: PONG
   
   # If not running, start Redis
   redis-server --daemonize yes
   ```

2. **Missing Dependencies**
   ```bash
   # Ensure all dependencies are installed
   pip install -r requirements.txt
   ```

3. **API Key Not Found**
   ```bash
   # Verify .env file exists and contains:
   # OPENAI_API_KEY=your-api-key-here
   ```

## 🤝 Contributing

We welcome contributions! Here's how to get started:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'Add some feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a new Pull Request
