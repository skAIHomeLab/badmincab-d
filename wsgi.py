####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

import os
import sys
import platform
import logging

# Set up logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

def get_platform_info():
    """Detect the operating system and architecture"""
    system = platform.system()
    machine = platform.machine()
    release = platform.release()
    
    logging.info(f"Detected Platform: {system} {release} ({machine})")
    return system

def setup_environment_paths():
    """Setup environment paths for both dev and frozen modes"""
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller bundle
        base_dir = os.path.dirname(sys.executable)
        system = get_platform_info()
        
        # PyInstaller 6.x uses _internal folder instead of bin
        if system == 'Darwin':  # macOS
            # macOS app bundle structure: BadminCAB.app/Contents/MacOS/
            # Resources are in: BadminCAB.app/Contents/Resources/
            contents_dir = os.path.dirname(base_dir)
            resources_dir = os.path.join(contents_dir, 'Resources')
            internal_dir = resources_dir if os.path.exists(resources_dir) else os.path.join(base_dir, '_internal')
        else:  # Windows and Linux
            internal_dir = os.path.join(base_dir, '_internal')
        
        logging.info(f"Frozen mode - Base: {base_dir}, Internal: {internal_dir}")
    else:
        # Development mode
        base_dir = os.path.abspath(".")
        internal_dir = base_dir
        logging.info(f"Dev mode - Base: {base_dir}")
    
    # Ensure internal directory exists
    os.makedirs(internal_dir, exist_ok=True)
    
    # Add internal to PATH for DLLs/dylibs
    if internal_dir not in os.environ['PATH']:
        os.environ['PATH'] = internal_dir + os.pathsep + os.environ['PATH']
        logging.debug(f"Added to PATH: {internal_dir}")
    
    return base_dir, internal_dir

def open_browser_platform_specific(url):
    """Open browser in a platform-specific way"""
    import webbrowser
    import threading
    import time
    
    system = get_platform_info()
    
    def delayed_open():
        time.sleep(1.5)  # Wait for server to start
        try:
            if system == 'Darwin':  # macOS
                # macOS-specific browser opening
                os.system(f'open "{url}"')
            elif system == 'Windows':
                # Windows-specific
                webbrowser.open(url)
            else:  # Linux
                webbrowser.open(url)
            logging.info(f"Browser opened: {url}")
        except Exception as e:
            logging.error(f"Failed to open browser: {e}")
    
    threading.Thread(target=delayed_open, daemon=True).start()

def start_server():
    """Start the Flask server with platform-specific configuration"""
    try:
        from waitress import serve
        from app import app
        
        system = get_platform_info()
        host = "127.0.0.1"
        port = 5000
        
        logging.info(f"Starting BadminCAB server on http://{host}:{port}")
        logging.info(f"Platform: {system}")
        logging.info(f"PyInstaller 6.x: Using _internal folder structure")
        
        # Open browser
        open_browser_platform_specific(f"http://{host}:{port}")
        
        # Start server with platform-specific settings
        if system == 'Darwin':  # macOS
            serve(
                app, 
                host=host, 
                port=port,
                threads=4,
                channel_timeout=30,
                cleanup_interval=10,
                _quiet=False
            )
        else:  # Windows and Linux
            serve(
                app, 
                host=host, 
                port=port,
                threads=4,
                _quiet=False
            )
            
    except Exception as e:
        logging.error(f"Server error: {e}")
        import traceback
        traceback.print_exc()
        
        # Keep console open on error
        input("\nPress Enter to close...")
        sys.exit(1)

if __name__ == "__main__":
    try:
        # Setup environment
        base_dir, internal_dir = setup_environment_paths()
        
        # Store paths for app.py to use
        # Note: Changed from 'BIN_DIR' to 'INTERNAL_DIR' for clarity
        os.environ['BADMINCAB_BASE_DIR'] = base_dir
        os.environ['BADMINCAB_INTERNAL_DIR'] = internal_dir
        os.environ['BADMINCAB_BIN_DIR'] = internal_dir  # Keep for backward compatibility
        
        logging.info(f"Environment configured:")
        logging.info(f"  BASE_DIR: {base_dir}")
        logging.info(f"  INTERNAL_DIR: {internal_dir}")
        
        # Start server
        start_server()
        
    except KeyboardInterrupt:
        logging.info("\nShutting down BadminCAB...")
        sys.exit(0)
    except Exception as e:
        logging.error(f"Startup error: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to close...")
        sys.exit(1)