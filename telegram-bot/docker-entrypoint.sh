#!/bin/bash
set -e

echo "Starting entrypoint script..."

# Only fix permissions if running as root
if [ "$(id -u)" = "0" ]; then
    echo "Running as root, fixing permissions..."
    
    # Ensure logs directory exists and has correct permissions
    if [ -d "/app/logs" ]; then
        echo "Fixing permissions for /app/logs..."
        chown -R appuser:appuser /app/logs 2>/dev/null || true
        chmod -R 755 /app/logs 2>/dev/null || true
    else
        echo "Creating /app/logs directory..."
        mkdir -p /app/logs
        chown -R appuser:appuser /app/logs 2>/dev/null || true
        chmod -R 755 /app/logs 2>/dev/null || true
    fi
    
    # Ensure shared directory is readable
    if [ -d "/shared" ]; then
        echo "Checking /shared directory..."
        ls -la /shared | head -5 || echo "Warning: Could not list /shared"
        # Try to fix permissions (might fail on read-only mounts, that's OK)
        chown -R appuser:appuser /shared 2>/dev/null || echo "Note: /shared is read-only mount, skipping chown"
        chmod -R 755 /shared 2>/dev/null || echo "Note: /shared is read-only mount, skipping chmod"
        
        # Verify appuser can read it
        if [ -r "/shared/__init__.py" ] || [ -d "/shared/messages" ]; then
            echo "✓ /shared directory is accessible"
        else
            echo "⚠ Warning: /shared might not be readable by appuser"
        fi
    else
        echo "⚠ Warning: /shared directory does not exist!"
    fi
    
    # Fix permissions for mounted /app directory (if writable)
    if [ -w "/app" ]; then
        echo "Ensuring /app directory is accessible..."
        # Only fix ownership if we can (might fail on some mounts)
        chown -R appuser:appuser /app 2>/dev/null || echo "Warning: Could not change ownership of /app (this is OK for volume mounts)"
    fi
    
    # Ensure PYTHONPATH is set (gosu should preserve it, but let's be explicit)
    export PYTHONPATH="${PYTHONPATH:-/app:/shared}"
    echo "PYTHONPATH=${PYTHONPATH}"
    
    # Verify Python can find shared module (as appuser)
    echo "Verifying Python can import shared module..."
    if gosu appuser python -c "import sys; sys.path = ['/app', '/shared'] + sys.path; import shared; print('✓ Shared module found')" 2>&1; then
        echo "✓ Python can import shared module"
    else
        echo "⚠ Warning: Python might not be able to import shared module"
        echo "Debugging info:"
        gosu appuser ls -la /shared 2>&1 | head -5 || true
        gosu appuser python -c "import sys; print('Python sys.path:', sys.path)" 2>&1 || true
    fi
    
    echo "Switching to appuser and executing command..."
    # Use env to ensure PYTHONPATH is passed to the new user
    exec gosu appuser env PYTHONPATH="${PYTHONPATH}" "$@"
else
    echo "Not running as root, executing command directly..."
    exec "$@"
fi

