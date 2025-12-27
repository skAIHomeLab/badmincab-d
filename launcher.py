"""
Launcher script for BadminCAB
This runs FIRST and sets up DLL paths before importing anything else
"""
import os
import sys

# Set up paths IMMEDIATELY before any imports
if hasattr(sys, 'frozen') and hasattr(sys, '_MEIPASS'):
    # Get the directory where the executable is located
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    bin_dir = os.path.join(exe_dir, 'bin')
    
    # Add bin to the PATH environment variable FIRST
    os.environ['PATH'] = bin_dir + os.pathsep + os.environ.get('PATH', '')
    
    # Add bin to Python path
    sys.path.insert(0, bin_dir)
    
    # For Windows: Add DLL directory
    if sys.platform == 'win32' and hasattr(os, 'add_dll_directory'):
        try:
            os.add_dll_directory(bin_dir)
        except (OSError, AttributeError):
            pass

# Now import and run the actual application
if __name__ == '__main__':
    # Import wsgi which will start the application
    import wsgi
