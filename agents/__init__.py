import sys
from types import ModuleType

# Setup dynamic fallback for google.adk
try:
    import google.adk
except ModuleNotFoundError:
    # Import fallback classes
    from agents.fallback_adk import Agent, SequentialAgent
    
    # Construct mock google package if it doesn't exist in sys.modules
    if 'google' not in sys.modules:
        google_mock = ModuleType('google')
        sys.modules['google'] = google_mock
    else:
        google_mock = sys.modules['google']
        
    # Construct google.adk mock sub-module
    adk_mock = ModuleType('google.adk')
    adk_mock.Agent = Agent
    adk_mock.SequentialAgent = SequentialAgent
    
    # Bind to sys.modules
    sys.modules['google.adk'] = adk_mock
    setattr(google_mock, 'adk', adk_mock)
