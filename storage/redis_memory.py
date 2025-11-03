import json
import logging
import redis
import time
import uuid
import os
from pathlib import Path
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Dict, List, Optional, Union, Callable, TypeVar, cast

# Type variable for function decorator
F = TypeVar('F', bound=Callable[..., Any])

# Ensure logs directory exists
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# Configure root logger
def setup_redis_logging():
    """Configure logging for Redis operations"""
    logger = logging.getLogger('RedisMemory')
    logger.setLevel(logging.DEBUG)
    
    # Clear existing handlers to avoid duplicate logs
    if logger.hasHandlers():
        logger.handlers.clear()
    
    # Create formatters
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)
    
    # File handler - one file per day
    log_file = log_dir / f"redis_operations_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    
    # Add handlers to the logger
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger

# Initialize logger
logger = setup_redis_logging()

class StateValidationError(Exception):
    """Raised when state validation fails"""
    pass

class RedisMemory:
    """Enhanced Redis-based state management with versioning and history tracking.
    
    Features:
    - Automatic state versioning
    - State change history
    - State validation
    - Error handling and retries
    - Type hints for better IDE support
    """
    
    def __init__(self, host: str = "localhost", port: int = 6379, db: int = 0, 
                 max_retries: int = 3, retry_delay: float = 0.1, log_level: str = 'INFO',
                 socket_timeout: int = 5, socket_connect_timeout: int = 5):
        """Initialize Redis memory with connection settings.
        
        Args:
            host: Redis server host
            port: Redis server port
            db: Redis database number
            max_retries: Maximum number of retries for failed operations
            retry_delay: Delay between retries in seconds
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        # Configure instance logger
        self.logger = logging.getLogger(f'RedisMemory-{host}:{port}/{db}')
        self.logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
        
        self.logger.info(f"Initializing RedisMemory - Host: {host}, Port: {port}, DB: {db}")
        self.logger.debug(f"Max retries: {max_retries}, Retry delay: {retry_delay}s")
        
        try:
            self.client = redis.Redis(
                host=host, 
                port=port, 
                db=db,
                decode_responses=False,  # We'll handle decoding manually
                socket_connect_timeout=socket_connect_timeout,
                socket_timeout=socket_timeout
            )
            self.max_retries = max_retries
            self.retry_delay = retry_delay
            self._ensure_connection()
            self.logger.info("RedisMemory initialized successfully")
        except Exception as e:
            self.logger.critical(f"Failed to initialize RedisMemory: {str(e)}")
            raise
    
    def _ensure_connection(self) -> None:
        """Verify Redis connection is working."""
        try:
            self.logger.debug("Testing Redis connection...")
            if not self.client.ping():
                raise redis.RedisError("Ping failed")
            self.logger.debug("Redis connection successful")
        except redis.RedisError as e:
            self.logger.error(f"Redis connection failed: {str(e)}")
            raise ConnectionError(f"Failed to connect to Redis: {str(e)}")
    
    def __del__(self):
        """Ensure Redis connection is closed when object is destroyed."""
        try:
            self.logger.info("RedisMemory instance is being garbage collected. Closing connections.")
            self.close()
        except Exception as e:
            # Log but don't raise exceptions in __del__
            self.logger.error(f"Error during RedisMemory cleanup: {str(e)}", exc_info=True)
    
    def _retry_on_failure(method: F) -> F:
        """Decorator to retry operations on Redis failures with detailed logging.
        
        Args:
            method: The method to decorate
            
        Returns:
            The decorated method with retry logic
        """
        @wraps(method)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            method_name = method.__name__
            request_id = str(uuid.uuid4())[:8]  # Short ID for request tracking
            
            # Log method entry with request ID
            self.logger.debug(
                f"[Req-{request_id}] Starting {method_name} "
                f"with args: {args}, kwargs: {kwargs}"
            )
            
            last_exception: Optional[Exception] = None
            start_time = time.time()
            
            for attempt in range(self.max_retries):
                try:
                    # Log retry attempt if not the first attempt
                    if attempt > 0:
                        self.logger.warning(
                            f"[Req-{request_id}] Retry {attempt}/{self.max_retries - 1} "
                            f"for {method_name}"
                        )
                    
                    # Execute the method
                    result = method(self, *args, **kwargs)
                    
                    # Calculate duration
                    duration = (time.time() - start_time) * 1000  # in milliseconds
                    
                    # Log success
                    self.logger.info(
                        f"[Req-{request_id}] {method_name} completed successfully "
                        f"in {duration:.2f}ms"
                    )
                    
                    # Log detailed result for debug level
                    if self.logger.isEnabledFor(logging.DEBUG):
                        result_repr = (
                            str(result)[:500] + '...' if len(str(result)) > 500 
                            else str(result)
                        )
                        self.logger.debug(
                            f"[Req-{request_id}] {method_name} result: {result_repr}"
                        )
                    
                    return result
                    
                except (redis.RedisError, json.JSONDecodeError) as e:
                    last_exception = e
                    retry_count = attempt + 1
                    wait_time = self.retry_delay * (2 ** attempt)  # Exponential backoff
                    
                    # Log the error with stack trace for debugging
                    self.logger.error(
                        f"[Req-{request_id}] Attempt {retry_count}/{self.max_retries} "
                        f"failed in {method_name}: {str(e)}",
                        exc_info=self.logger.isEnabledFor(logging.DEBUG)  # Full traceback in debug
                    )
                    
                    # Log retry information
                    if attempt < self.max_retries - 1:
                        self.logger.warning(
                            f"[Req-{request_id}] Retrying {method_name} in "
                            f"{wait_time:.2f}s..."
                        )
                        time.sleep(wait_time)
                    
            # If we get here, all retries have failed
            duration = (time.time() - start_time) * 1000  # in milliseconds
            error_msg = (
                f"[Req-{request_id}] {method_name} failed after {self.max_retries} "
                f"attempts and {duration:.2f}ms. Last error: {str(last_exception)}"
            )
            self.logger.critical(error_msg, exc_info=True)
            
            # Re-raise the last exception
            raise last_exception if last_exception else Exception(
                f"[Req-{request_id}] Unknown error in Redis operation"
            )
            
        return cast(F, wrapper)
    
    @_retry_on_failure
    def load(self, key: str, validate: bool = True) -> Dict[str, Any]:
        """Load state for a given key.
        
        Args:
            key: The key to load state for
            validate: If True, validate the loaded state
            
        Returns:
            Dict containing the state data
            
        Raises:
            ValueError: If the data is not valid JSON
            StateValidationError: If validation fails
        """
        self.logger.debug(f"Loading state for key: {key}")
        try:
            data = self.client.get(key)
            if not data:
                self.logger.info(f"No existing state found for key '{key}'. Creating initial state.")
                return self._create_initial_state(key)
                
            state = json.loads(data)
            self.logger.debug(f"Successfully loaded state for key: {key}")
            
            if validate:
                self.logger.debug(f"Validating state for key: {key}")
                self._validate_state(state)
                self.logger.debug(f"State validation successful for key: {key}")
                
            state_size = len(data) / 1024  # Size in KB
            history_entries = len(state.get('history', []))
            self.logger.info(
                f"Loaded state - Key: {key}, Size: {state_size:.2f}KB, "
                f"History entries: {history_entries}"
            )
            
            return state
            
        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON data in Redis for key {key}: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            raise ValueError(error_msg)
        except Exception as e:
            self.logger.error(f"Error loading state for key {key}: {str(e)}", exc_info=True)
            raise
    
    @_retry_on_failure
    def save(self, key: str, state: Dict[str, Any]) -> None:
        """Save state for a given key.
        
        Args:
            key: The key to save state under
            state: The state dictionary to save
            
        Raises:
            StateValidationError: If state validation fails
            redis.RedisError: If there's an error saving to Redis
        """
        self.logger.debug(f"Starting save operation for key: {key}")
        
        try:
            # Validate state first
            self.logger.debug("Validating state before save")
            self._validate_state(state)
            
            # Add/update metadata
            current_time = datetime.utcnow().isoformat()
            state['_meta'] = state.get('_meta', {})
            previous_version = state['_meta'].get('version', '1.0.0')
            
            # Update metadata
            state['_meta'].update({
                'version': previous_version,
                'last_updated': current_time,
                'modified': True
            })
            
            # Initialize history if it doesn't exist
            if 'history' not in state:
                state['history'] = []
                self.logger.debug("Initialized empty history for state")
            
            # Add save event to history
            history_entry = {
                'id': str(uuid.uuid4()),
                'timestamp': current_time,
                'event': 'state_saved',
                'version': previous_version,
                'data_size': len(str(state))
            }
            state['history'].append(history_entry)
            
            # Keep history size manageable
            if len(state['history']) > 100:  # Keep last 100 history entries
                removed_entries = len(state['history']) - 100
                state['history'] = state['history'][-100:]
                self.logger.debug(f"Trimmed {removed_entries} old history entries")
            
            # Serialize and save
            self.logger.debug("Serializing state to JSON")
            serialized = json.dumps(state, ensure_ascii=False)
            state_size_kb = len(serialized) / 1024
            
            self.logger.info(
                f"Saving state - Key: {key}, Size: {state_size_kb:.2f}KB, "
                f"History entries: {len(state['history'])}"
            )
            
            # Save to Redis
            self.client.set(key, serialized.encode('utf-8'))
            self.logger.info(f"Successfully saved state for key: {key}")
            
        except Exception as e:
            self.logger.error(
                f"Failed to save state for key {key}: {str(e)}",
                exc_info=True
            )
            raise
    
    @_retry_on_failure
    def _validate_state(self, state: Dict[str, Any]) -> None:
        """Validate the structure of a state dictionary.
        
        Args:
            state: The state dictionary to validate
            
        Raises:
            StateValidationError: If the state is invalid
        """
        self.logger.debug("Validating state structure")
        
        required_keys = {'data', 'history', 'version'}
        missing_keys = required_keys - state.keys()
        
        if missing_keys:
            error_msg = f"Invalid state structure. Missing required keys: {missing_keys}"
            self.logger.error(error_msg)
            self.logger.debug(f"Invalid state content: {state}")
            raise StateValidationError(error_msg)
            
        self.logger.debug("State validation successful")
    
    def _create_initial_state(self, key: str) -> Dict[str, Any]:
        """Create and return an initial state for a new key.
        
        Args:
            key: The key to create initial state for
            
        Returns:
            Dict containing the initial state
        """
        self.logger.info(f"Creating initial state for key: {key}")
        
        initial_state = {
            'data': {},
            'history': [],
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'version': '1.0.0',
            'metadata': {
                'key': key,
                'created_by': 'system',
                'last_modified_by': 'system',
                'initialized_at': datetime.utcnow().isoformat(),
                'access_count': 0,
                'last_accessed': datetime.utcnow().isoformat()
            }
        try:
        # Validate state first
        self.logger.debug("Validating state before save")
        self._validate_state(state)
        
        # Add/update metadata
        now = datetime.now(timezone.utc).isoformat()
        state['_meta'] = state.get('_meta', {})
        previous_version = state['_meta'].get('version', '1.0.0')
        
        # Update metadata
        state['_meta'].update({
            'version': previous_version,
            'last_updated': now,
            'modified': True
        })
        
        # Initialize history if it doesn't exist
        if 'history' not in state:
            state['history'] = []
            self.logger.debug("Initialized empty history for state")
        
        # Add save event to history
        history_entry = {
            'id': str(uuid.uuid4()),
            'timestamp': now,
            'event': 'state_saved',
            'version': previous_version,
            'data_size': len(str(state))
        }
        state['history'].append(history_entry)
        
        # Keep history size manageable
        if len(state['history']) > 100:  # Keep last 100 history entries
            removed_entries = len(state['history']) - 100
            state['history'] = state['history'][-100:]
            self.logger.debug(f"Trimmed {removed_entries} old history entries")
            
            # Initialize history if it doesn't exist
            if 'history' not in state:
                state['history'] = []
                self.logger.debug("Initialized empty history")
            
            # Create history entry
            entry_id = str(uuid.uuid4())
            timestamp = datetime.utcnow().isoformat()
            
            history_entry = {
                'id': entry_id,
                'timestamp': timestamp,
                'event': event_type,
                'data': data
            }
            
            # Add to history
            state['history'].append(history_entry)
            self.logger.debug(
                f"Added history entry - ID: {entry_id}, "
                f"Event: {event_type}, Data size: {len(str(data))} bytes"
            )
            
            # Save the updated state
            self.save(key, state)
            self.logger.info(f"Successfully appended to history for key: {key}")
            
        except Exception as e:
            self.logger.error(
                f"Failed to append to history for key {key}: {str(e)}",
                exc_info=True
            )
            raise
    
    @_retry_on_failure
    def get_history(self, key: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get the history for a state key.
        
        Args:
            key: The state key
            limit: Maximum number of history entries to return (default: 50, max: 1000)
            
        Returns:
            List of history entries, most recent first
            
        Raises:
            ValueError: If the limit is invalid
            redis.RedisError: If there's an error loading the state
        """
        self.logger.debug(f"Getting history for key: {key}, limit: {limit}")
        
        # Validate limit
        if not isinstance(limit, int) or limit <= 0:
            error_msg = f"Invalid limit: {limit}. Must be a positive integer"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
            
        # Cap the limit to prevent excessive memory usage
        limit = min(limit, 1000)
        
        try:
            # Load the state and get history
            state = self.load(key, validate=False)
            history = state.get('history', [])
            
            # Get the most recent entries
            result = history[-limit:]
            
            self.logger.info(
                f"Retrieved {len(result)} history entries for key: {key} "
                f"(total available: {len(history)})"
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                f"Failed to get history for key {key}: {str(e)}",
                exc_info=True
            )
            raise
    
    @_retry_on_failure
    def clear_state(self, key: str) -> bool:
        """Clear all state for a key.
        
        Args:
            key: The key to clear
            
        Returns:
            bool: True if the key existed and was deleted, False otherwise
            
        Raises:
            redis.RedisError: If there's an error communicating with Redis
        """
        self.logger.warning(f"Clearing state for key: {key}")
        
        try:
            # Check if key exists first
            if not self.client.exists(key):
                self.logger.info(f"Key '{key}' does not exist, nothing to clear")
                return False
                
            # Delete the key
            result = self.client.delete(key)
            
            if result > 0:
                self.logger.info(f"Successfully cleared state for key: {key}")
                return True
            else:
                self.logger.warning(f"Failed to clear state for key: {key}")
                return False
                
        except Exception as e:
            self.logger.error(
                f"Error clearing state for key {key}: {str(e)}",
                exc_info=True
            )
            raise
    
    @_retry_on_failure
    def get_state_keys(self, pattern: str = '*') -> List[str]:
        """Get all state keys matching a pattern.
        
        Args:
            pattern: Redis pattern to match keys against (default: '*' for all keys)
            
        Returns:
            List of matching keys (decoded to UTF-8 strings)
            
        Raises:
            redis.RedisError: If there's an error communicating with Redis
        """
        self.logger.debug(f"Getting keys matching pattern: {pattern}")
        
        try:
            keys = self.client.keys(pattern)
            decoded_keys = [key.decode('utf-8') for key in keys]
            
            self.logger.info(
                f"Found {len(decoded_keys)} keys matching pattern '{pattern}': "
                f"{', '.join(decoded_keys[:5])}{'...' if len(decoded_keys) > 5 else ''}"
            )
            
            return decoded_keys
            
        except Exception as e:
            self.logger.error(
                f"Error getting keys for pattern '{pattern}': {str(e)}",
                exc_info=True
            )
            raise
    
    def close(self) -> None:
        """Close the Redis connection.
        
        This should be called when the RedisMemory instance is no longer needed
        to properly release resources.
        """
        self.logger.info("Closing Redis connection")
        try:
            self.client.close()
            self.logger.info("Redis connection closed successfully")
        except Exception as e:
            self.logger.error(
                f"Error closing Redis connection: {str(e)}",
                exc_info=True
            )
            raise