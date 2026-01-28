"""
Custom exceptions for MCP-NetSim
"""


class MCPNetSimError(Exception):
    """Base exception for MCP-NetSim"""
    pass


class ConvergenceError(MCPNetSimError):
    """Raised when simulation fails to converge"""
    
    def __init__(self, message: str, iterations: int = 0, **kwargs):
        super().__init__(message)
        self.iterations = iterations
        self.details = kwargs


class NetworkError(MCPNetSimError):
    """Raised when network analysis fails"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs


class MarketError(MCPNetSimError):
    """Raised when market optimization fails"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(message)
        self.details = kwargs


class ConfigurationError(MCPNetSimError):
    """Raised when configuration is invalid"""
    pass


class ValidationError(MCPNetSimError):
    """Raised when input validation fails"""
    pass
