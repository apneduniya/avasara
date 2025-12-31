"""
Path setup for shared module imports.

This module ensures the shared package is available for import,
handling both Docker and local development environments.
"""
import sys
import os
import importlib.util
from pathlib import Path


def setup_shared_module() -> None:
    """Setup shared module path and ensure it can be imported."""
    pythonpath = os.environ.get("PYTHONPATH", "")
    is_docker = "/shared" in pythonpath or any("/shared" in p for p in sys.path)
    
    # Docker environment: ensure /shared is accessible
    if os.path.exists("/shared") and os.path.isdir("/shared"):
        if "/shared" not in sys.path:
            sys.path.insert(0, "/shared")
        
        # Force import shared module using importlib if it's not already imported
        if "shared" not in sys.modules:
            try:
                spec = importlib.util.spec_from_file_location("shared", "/shared/__init__.py")
                if spec and spec.loader:
                    shared_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(shared_module)
                    sys.modules["shared"] = shared_module
            except Exception:
                # Fallback: try normal import
                try:
                    import shared  # noqa: F401
                except ImportError:
                    pass
    
    # Local development: add workspace root to path
    if not is_docker:
        # path_setup.py is at: telegram-bot/app/core/path_setup.py
        # Go up 4 levels to reach workspace root
        workspace_root = Path(__file__).parent.parent.parent.parent
        workspace_root_str = str(workspace_root)
        shared_path = workspace_root / "shared"
        
        if workspace_root_str not in sys.path and shared_path.exists() and shared_path.is_dir():
            sys.path.insert(0, workspace_root_str)


# Run setup immediately when this module is imported
setup_shared_module()

