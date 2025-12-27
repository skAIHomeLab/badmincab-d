"""
PyInstaller runtime hook for BadminCAB
Updated for PyInstaller 6.17.0 which uses _internal folder instead of bin
This runs BEFORE the application starts
Ensures DLLs are found in _internal folder
"""
import os
import sys

if hasattr(sys, 'frozen'):
    # Get the directory where the executable is located
    exe_dir = os.path.dirname(sys.executable)
    
    # PyInstaller 6.x uses _internal folder instead of bin
    internal_dir = os.path.join(exe_dir, '_internal')
    
    # CRITICAL: Add _internal directory to Python path FIRST
    if os.path.exists(internal_dir):
        if internal_dir not in sys.path:
            sys.path.insert(0, internal_dir)
        
        # For Windows - set up DLL search
        if sys.platform == 'win32':
            # Method 1: Python 3.8+ add_dll_directory
            if hasattr(os, 'add_dll_directory'):
                try:
                    os.add_dll_directory(internal_dir)
                    os.add_dll_directory(exe_dir)
                except (OSError, AttributeError):
                    pass
            
            # Method 2: Set PATH environment variable
            current_path = os.environ.get('PATH', '')
            new_path = internal_dir + os.pathsep + exe_dir + os.pathsep + current_path
            os.environ['PATH'] = new_path
            
            # Method 3: Set current directory temporarily
            try:
                original_dir = os.getcwd()
                os.chdir(internal_dir)
            except:
                pass