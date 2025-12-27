#!/usr/bin/env python3
####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

"""
Build script for BadminCAB Badminton Court Allocation with licensing
Updated for PyInstaller 6.17.0 and Python 3.13
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(cmd, cwd=None):
    """Run a command and return the result"""
    print(f"Running: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        return False

def setup_build_environment():
    """Setup the build environment"""
    print("Setting up build environment...")
    
    # Check Python version
    python_version = sys.version_info
    print(f"Python version: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # Install required packages
    packages = [
        'flask==2.3.2',
        'pyjwt==2.8.0',
        'cryptography==41.0.3',
        'requests==2.31.0',
        'waitress==2.1.2',
        'pyinstaller==6.17.0'  # Updated for Python 3.13 support
    ]
    
    for package in packages:
        print(f"Installing {package}...")
        if not run_command([sys.executable, '-m', 'pip', 'install', package]):
            print(f"Failed to install {package}")
            return False
    
    return True

def create_templates_dir():
    """Create templates directory if it doesn't exist"""
    templates_dir = Path('templates')
    templates_dir.mkdir(exist_ok=True)
    
    if not (templates_dir / 'license.html').exists():
        print("Warning: license.html template not found in templates/ directory")
        print("Please ensure you have the license.html file in the templates/ directory")

def create_default_csv_files():
    """Create default CSV files if they don't exist"""
    static_dir = Path('static')
    static_dir.mkdir(exist_ok=True)
    
    players_file = static_dir / 'Players.csv'
    if not players_file.exists():
        with open(players_file, 'w', newline='', encoding='utf-8') as f:
            f.write("Satheesh\nStanley\nSeeni\nSanthosh\nSurya\nSiva\nSri\nSubbu\n")
        print(f"Created default {players_file}")
    
    teams_file = static_dir / 'Teams.csv'
    if not teams_file.exists():
        with open(teams_file, 'w', newline='', encoding='utf-8') as f:
            f.write("Satheesh,Stanley\nSeeni,Santhosh\nSurya,Siva\nSri,Subbu\n")
        print(f"Created default {teams_file}")

def check_required_files():
    """Check if all required files exist"""
    required_files = [
        'wsgi.py',
        'app.py', 
        'license_manager.py',
        'BadminCAB_app.spec',
        'pyi_rth_badmincab.py',
        'templates/license.html',
        'templates/index.html',
        'static/Players.csv',
        'static/Teams.csv'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print("Missing required files:")
        for file_path in missing_files:
            print(f"  - {file_path}")
        return False
    
    print("✓ All required files found")
    return True

def build_application():
    """Build the application using PyInstaller"""
    print("\n" + "="*60)
    print("Building application with PyInstaller 6.17.0...")
    print("="*60 + "\n")
    
    spec_file = 'BadminCAB_app.spec'
    if not Path(spec_file).exists():
        print(f"Error: {spec_file} not found!")
        print("Please ensure the PyInstaller spec file exists.")
        return False
    
    runtime_hook = 'pyi_rth_badmincab.py'
    if not Path(runtime_hook).exists():
        print(f"Error: {runtime_hook} not found!")
        print("Runtime hook is required for DLL loading.")
        return False
    
    print(f"✓ Spec file found: {spec_file}")
    print(f"✓ Runtime hook found: {runtime_hook}")
    
    # Clean previous builds
    if os.path.exists('dist'):
        print("\nCleaning previous dist/ directory...")
        shutil.rmtree('dist')
        print("✓ Cleaned dist/")
    
    if os.path.exists('build'):
        print("Cleaning previous build/ directory...")
        shutil.rmtree('build')
        print("✓ Cleaned build/")
    
    print("\nStarting PyInstaller build...\n")
    
    # Build with spec file
    if not run_command([sys.executable, '-m', 'PyInstaller', '--clean', '--noconfirm', spec_file]):
        print("\n❌ PyInstaller build FAILED")
        return False
    
    print("\n" + "="*60)
    print("Build completed!")
    print("="*60 + "\n")
    
    # Verify the build
    exe_path = Path('dist/BadminCAB/BadminCAB.exe')
    if exe_path.exists():
        print(f"✓ Executable created: {exe_path}")
        print(f"  Size: {exe_path.stat().st_size / (1024*1024):.1f} MB")
        
        # Check for _internal folder (PyInstaller 6.x structure)
        dist_path = Path('dist/BadminCAB')
        internal_path = dist_path / '_internal'
        
        if internal_path.exists():
            print(f"\n✓ _internal folder structure verified:")
            
            # Count files
            dll_files = list(internal_path.glob('*.dll'))
            pyd_files = list(internal_path.glob('*.pyd'))
            
            print(f"  - DLL files: {len(dll_files)}")
            print(f"  - PYD files: {len(pyd_files)}")
            
            # Check templates
            templates_path = internal_path / 'templates'
            if templates_path.exists():
                html_files = list(templates_path.glob('*.html'))
                print(f"  - Templates: {len(html_files)} HTML files")
            else:
                print(f"  ⚠ Warning: templates/ folder not found in _internal/")
            
            # Check static
            static_path = internal_path / 'static'
            if static_path.exists():
                csv_files = list(static_path.glob('*.csv'))
                print(f"  - Static files: {len(csv_files)} CSV files")
            else:
                print(f"  ⚠ Warning: static/ folder not found in _internal/")
            
            # Check root directory
            root_files = [f for f in dist_path.iterdir() if f.is_file()]
            root_folders = [f for f in dist_path.iterdir() if f.is_dir()]
            
            print(f"\n✓ Root directory check:")
            print(f"  - Files in root: {len(root_files)} (should be 1 - the exe)")
            print(f"  - Folders in root: {len(root_folders)} (should be 1 - _internal/)")
            
            if len(root_files) == 1 and len(root_folders) == 1:
                print(f"  ✓ Perfect! Clean root directory structure")
            else:
                print(f"  ⚠ Warning: Unexpected items in root:")
                for f in root_files:
                    if f.name != 'BadminCAB.exe':
                        print(f"    File: {f.name}")
                for f in root_folders:
                    if f.name != '_internal':
                        print(f"    Folder: {f.name}")
        else:
            print(f"\n❌ ERROR: _internal/ folder not found!")
            print(f"   Expected: {internal_path}")
            return False
    else:
        print(f"\n❌ ERROR: Executable not found at {exe_path}")
        return False
    
    return True

def create_test_script():
    """Create a test script for easy testing"""
    test_script = '''@echo off
echo Starting BadminCAB Test...
echo.
cd dist\\BadminCAB
echo Current directory: %CD%
echo.
echo Files in root:
dir /b
echo.
echo Files in _internal:
dir /b _internal
echo.
echo Starting application...
echo.
BadminCAB.exe
pause
'''
    
    with open('test_app.bat', 'w') as f:
        f.write(test_script)
    
    print("\n✓ Created test_app.bat for easy testing")

def main():
    """Main build process"""
    print("\n" + "="*60)
    print("BadminCAB - Build Script v27")
    print("PyInstaller 6.17.0 + Python 3.13")
    print("="*60 + "\n")
    
    # Check required files first
    print("Step 1: Checking required files...")
    if not check_required_files():
        print("\n❌ Build cannot continue - missing required files")
        print("\nMake sure you have:")
        print("  - pyi_rth_badmincab.py (runtime hook)")
        print("  - BadminCAB_app.spec")
        print("  - app.py")
        print("  - license_manager.py")
        print("  - wsgi.py")
        print("  - templates/ folder with HTML files")
        print("  - static/ folder with CSV files")
        return False  
    
    # Setup environment
    print("\nStep 2: Setting up build environment...")
    if not setup_build_environment():
        print("\n❌ Failed to setup build environment")
        return False
    
    # Create templates directory and default CSV files
    print("\nStep 3: Preparing resources...")
    create_templates_dir()
    create_default_csv_files()
      
    # Build application
    print("\nStep 4: Building application...")
    if not build_application():
        print("\n❌ Build FAILED")
        return False
    
    # Create test script
    create_test_script()
    
    print("\n" + "="*60)
    print("BUILD COMPLETED SUCCESSFULLY!")
    print("="*60)
    
    print("\n📦 DEPLOYMENT PACKAGE:")
    print("  Location: dist/BadminCAB/")
    print("  Structure:")
    print("    ├── BadminCAB.exe    (Main executable)")
    print("    └── _internal/       (All supporting files - NEW in PyInstaller 6.x)")
    print("        ├── *.dll, *.pyd")
    print("        ├── templates/")
    print("        ├── static/")
    print("        └── (license files created at runtime)")
    
    print("\n🧪 TESTING:")
    print("  Option 1 (Quick): Run test_app.bat")
    print("  Option 2 (Manual):")
    print("    cd dist\\BadminCAB")
    print("    BadminCAB.exe")
    
    print("\n📋 WHAT TO EXPECT:")
    print("  1. Console window opens (debug mode)")
    print("  2. Shows: 'Base path: ...', 'Bin path: ...'")
    print("  3. Shows: 'Template folder: ...', 'Templates exist: True'")
    print("  4. Browser opens to http://127.0.0.1:5000")
    print("  5. License activation page displays")
    
    print("\n🔑 TRIAL KEY:")
    print("  TRIAL-2025-BADMINCAB")
    
    print("\n⚠️  IF APPLICATION DOESN'T START:")
    print("  1. Look at console output for errors")
    print("  2. Check if _internal/ folder exists")
    print("  3. Check if _internal/templates/ and _internal/static/ exist")
    print("  4. Try running from command line to see errors")
    print("  5. Check if python313.dll is in _internal/")
    
    print("\n✅ Ready for distribution!")
    print("="*60 + "\n")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Build interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)