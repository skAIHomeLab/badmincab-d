#!/usr/bin/env python3
"""
Kill Process on Port 5000
Utility script to terminate any process running on port 5000
"""

import subprocess
import sys
import os

def kill_port_5000():
    """Kill any process running on port 5000"""
    try:
        if os.name == 'nt':  # Windows
            print("🔍 Searching for processes on port 5000...")
            
            # Get all network connections
            result = subprocess.run(
                ['netstat', '-ano'], 
                capture_output=True, 
                text=True,
                check=True
            )
            
            found = False
            pids_killed = []
            
            for line in result.stdout.split('\n'):
                if ':5000' in line and 'LISTENING' in line:
                    parts = line.split()
                    pid = parts[-1]
                    
                    if pid not in pids_killed:
                        print(f"📌 Found process on port 5000 (PID: {pid})")
                        
                        # Get process name
                        try:
                            tasklist_result = subprocess.run(
                                ['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'],
                                capture_output=True,
                                text=True
                            )
                            process_name = tasklist_result.stdout.split(',')[0].strip('"')
                            print(f"   Process name: {process_name}")
                        except:
                            process_name = "Unknown"
                        
                        # Kill the process
                        kill_result = subprocess.run(
                            ['taskkill', '/PID', pid, '/F'], 
                            capture_output=True,
                            text=True
                        )
                        
                        if kill_result.returncode == 0:
                            print(f"✅ Successfully killed process {pid}")
                            pids_killed.append(pid)
                            found = True
                        else:
                            print(f"❌ Failed to kill process {pid}")
                            print(f"   Error: {kill_result.stderr.strip()}")
            
            if not found:
                print("✓ No process found running on port 5000")
            else:
                print(f"\n✅ Killed {len(pids_killed)} process(es)")
            
            return found
            
        else:  # Linux/Mac
            print("🔍 Searching for processes on port 5000...")
            
            # Use lsof to find process
            result = subprocess.run(
                ['lsof', '-i', ':5000', '-t'],
                capture_output=True,
                text=True
            )
            
            if result.stdout.strip():
                pids = result.stdout.strip().split('\n')
                for pid in pids:
                    print(f"📌 Found process on port 5000 (PID: {pid})")
                    subprocess.run(['kill', '-9', pid])
                    print(f"✅ Killed process {pid}")
                return True
            else:
                print("✓ No process found running on port 5000")
                return False
                
    except subprocess.CalledProcessError as e:
        print(f"❌ Error executing command: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def main():
    print("="*60)
    print("BadminCAB - Kill Port 5000 Utility")
    print("="*60)
    print()
    
    killed = kill_port_5000()
    
    print()
    print("="*60)
    
    if killed:
        print("Done! Port 5000 is now free.")
    else:
        print("Done! Port 5000 was already free.")
    
    print("="*60)
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
