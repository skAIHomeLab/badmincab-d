#!/usr/bin/env python3
"""
Diagnostic script to check BadminCAB build issues
Run this to see what's wrong with your current build
"""

import os
import sys
from pathlib import Path

def check_file(filepath, description):
    """Check if a file exists and show details"""
    path = Path(filepath)
    if path.exists():
        if path.is_file():
            size = path.stat().st_size
            print(f"  ✓ {description}")
            print(f"    Path: {filepath}")
            print(f"    Size: {size:,} bytes")
        else:
            print(f"  ✓ {description} (folder)")
            print(f"    Path: {filepath}")
        return True
    else:
        print(f"  ❌ {description} NOT FOUND")
        print(f"    Expected: {filepath}")
        return False

def check_folder_contents(folder, pattern="*"):
    """Check contents of a folder"""
    path = Path(folder)
    if path.exists():
        files = list(path.glob(pattern))
        print(f"    Contents ({pattern}): {len(files)} files")
        if len(files) < 20:
            for f in files[:10]:
                print(f"      - {f.name}")
            if len(files) > 10:
                print(f"      ... and {len(files) - 10} more")
        return len(files)
    return 0

print("="*70)
print("BadminCAB Build Diagnostic Tool")
print("="*70)

print("\n1. CHECKING SOURCE FILES:")
print("-" * 70)

required_source = [
    ('wsgi.py', 'Entry point'),
    ('app.py', 'Main application'),
    ('license_manager.py', 'License manager'),
    ('BadminCAB_app.spec', 'PyInstaller spec'),
    ('pyi_rth_badmincab.py', 'Runtime hook (CRITICAL!)'),
    ('templates/index.html', 'Main template'),
    ('templates/license.html', 'License template'),
    ('static/Players.csv', 'Players data'),
    ('static/Teams.csv', 'Teams data'),
]

all_source_ok = True
for filepath, description in required_source:
    if not check_file(filepath, description):
        all_source_ok = False

if not all_source_ok:
    print("\n❌ PROBLEM: Missing source files!")
    print("   You need all the files listed above to build.")
    print("   Copy the missing files from the artifacts provided.")
    sys.exit(1)

print("\n2. CHECKING BUILD OUTPUT:")
print("-" * 70)

build_files = [
    ('dist/BadminCAB/BadminCAB.exe', 'Main executable'),
    ('dist/BadminCAB/bin', 'Bin folder'),
    ('dist/BadminCAB/bin/templates', 'Templates folder'),
    ('dist/BadminCAB/bin/static', 'Static folder'),
]

has_build = True
for filepath, description in build_files:
    if not check_file(filepath, description):
        has_build = False

if not has_build:
    print("\n❌ BUILD NOT COMPLETE!")
    print("   Run: python build.py")
    print("   Or:  pyinstaller --clean BadminCAB_app.spec")
    sys.exit(1)

print("\n3. CHECKING BIN FOLDER CONTENTS:")
print("-" * 70)

bin_path = Path('dist/BadminCAB/bin')

if bin_path.exists():
    dll_count = check_folder_contents(bin_path, "*.dll")
    pyd_count = check_folder_contents(bin_path, "*.pyd")
    
    print(f"\n  Summary:")
    print(f"    DLL files: {dll_count} (should be 30-60)")
    print(f"    PYD files: {pyd_count} (should be 15-30)")
    
    if dll_count == 0:
        print(f"\n  ❌ NO DLL FILES FOUND!")
        print(f"     This means PyInstaller didn't move files to bin/")
        print(f"     Check your BadminCAB_app.spec file")
    
    if pyd_count == 0:
        print(f"\n  ❌ NO PYD FILES FOUND!")
        print(f"     Python extensions are missing")

    # Check for critical DLLs
    print(f"\n  Checking critical files:")
    critical_files = [
        'python39.dll',
        'python3.dll',
        '_socket.pyd',
        '_ssl.pyd',
        'base_library.zip',
    ]
    
    for filename in critical_files:
        filepath = bin_path / filename
        if filepath.exists():
            print(f"    ✓ {filename}")
        else:
            print(f"    ❌ {filename} - MISSING!")

print("\n4. CHECKING ROOT DIRECTORY:")
print("-" * 70)

root_path = Path('dist/BadminCAB')
root_files = [f for f in root_path.iterdir() if f.is_file()]
root_folders = [f for f in root_path.iterdir() if f.is_dir()]

print(f"  Files in root: {len(root_files)}")
for f in root_files:
    print(f"    - {f.name}")

print(f"  Folders in root: {len(root_folders)}")
for f in root_folders:
    print(f"    - {f.name}/")

if len(root_files) > 1:
    print(f"\n  ⚠️  WARNING: Expected only BadminCAB.exe in root!")
    print(f"     Extra files might cause issues.")

print("\n5. CHECKING TEMPLATES AND STATIC:")
print("-" * 70)

templates_path = bin_path / 'templates'
if templates_path.exists():
    html_files = list(templates_path.glob('*.html'))
    print(f"  Templates: {len(html_files)} HTML files")
    for f in html_files:
        print(f"    - {f.name}")
else:
    print(f"  ❌ Templates folder not found!")

static_path = bin_path / 'static'
if static_path.exists():
    static_files = list(static_path.glob('*'))
    print(f"  Static: {len(static_files)} files")
    for f in static_files[:10]:
        print(f"    - {f.name}")
else:
    print(f"  ❌ Static folder not found!")

print("\n6. TESTING RUNTIME HOOK:")
print("-" * 70)

runtime_hook = Path('pyi_rth_badmincab.py')
if runtime_hook.exists():
    with open(runtime_hook, 'r') as f:
        content = f.read()
        if 'add_dll_directory' in content:
            print("  ✓ Runtime hook contains DLL loading code")
        else:
            print("  ⚠️  Runtime hook missing DLL loading code")
        
        if 'sys.path.insert' in content:
            print("  ✓ Runtime hook contains sys.path modification")
        else:
            print("  ⚠️  Runtime hook missing sys.path modification")
else:
    print("  ❌ Runtime hook file not found!")

print("\n7. CHECKING SPEC FILE:")
print("-" * 70)

spec_file = Path('BadminCAB_app.spec')
if spec_file.exists():
    with open(spec_file, 'r') as f:
        content = f.read()
        
        if 'pyi_rth_badmincab.py' in content:
            print("  ✓ Spec file references runtime hook")
        else:
            print("  ❌ Spec file does NOT reference runtime hook!")
            print("     Add: runtime_hooks=['pyi_rth_badmincab.py']")
        
        if "debug=True" in content:
            print("  ✓ Debug mode enabled (good for troubleshooting)")
        else:
            print("  ℹ️  Debug mode disabled")
        
        if "console=True" in content:
            print("  ✓ Console enabled (good for troubleshooting)")
        else:
            print("  ℹ️  Console disabled (won't see errors)")

print("\n" + "="*70)
print("DIAGNOSTIC COMPLETE")
print("="*70)

print("\n📋 NEXT STEPS:")

if not all_source_ok:
    print("  1. ❌ Add missing source files")
    print("  2. Then run: python build.py")
elif not has_build:
    print("  1. Run: python build.py")
    print("  2. Watch for errors during build")
else:
    print("  1. Try running: dist\\BadminCAB\\BadminCAB.exe")
    print("  2. Watch console output for errors")
    print("  3. If no console appears, check if console=True in spec")
    print("  4. If application crashes silently:")
    print("     - Open command prompt")
    print("     - cd dist\\BadminCAB")
    print("     - Run: BadminCAB.exe")
    print("     - Look for error messages")

print("\n💡 COMMON ISSUES:")
print("  - No console output: Set console=True in spec file")
print("  - DLL not found: Check runtime hook is working")
print("  - Templates not found: Check bin/templates/ exists")
print("  - Nothing happens: Check if python39.dll is in bin/")

print("\n" + "="*70)
