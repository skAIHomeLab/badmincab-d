import subprocess
import os
import sys

def check_admin_rights():
    """Check if running with administrator privileges"""
    try:
        result = subprocess.run(['net', 'session'], capture_output=True, text=True)
        return result.returncode == 0
    except:
        return False

def create_cert_and_sign_no_admin(exe_path, publisher_name="SKSami"):
    """Create certificate and sign without requiring admin rights"""
    
    abs_exe_path = os.path.abspath(exe_path)
    
    ps_script = f'''
    try {{
        Write-Output "Creating certificate for current user (no admin required)..."
        
        # Create certificate in CurrentUser store
        $cert = New-SelfSignedCertificate `
            -Type CodeSigningCert `
            -Subject "CN={publisher_name}" `
            -CertStoreLocation Cert:\\CurrentUser\\My `
            -NotAfter (Get-Date).AddYears(2) `
            -KeyUsage DigitalSignature
        
        Write-Output "Certificate created: $($cert.Subject)"
        Write-Output "Thumbprint: $($cert.Thumbprint)"
        
        # Sign the executable
        Write-Output "Signing executable..."
        $signature = Set-AuthenticodeSignature -FilePath "{abs_exe_path}" -Certificate $cert -TimestampServer "http://timestamp.digicert.com"
        
        Write-Output "Signing completed with status: $($signature.Status)"
        
        if ($signature.Status -eq "Valid") {{
            Write-Output "SUCCESS: Executable signed successfully"
            Write-Output "Publisher should show as: {publisher_name}"
        }} else {{
            Write-Output "WARNING: Signing status is $($signature.Status)"
            Write-Output "This may still work for firewall display"
        }}
        
        # Install to CurrentUser trusted store (no admin needed)
        Write-Output "Installing certificate to current user trusted store..."
        $store = New-Object System.Security.Cryptography.X509Certificates.X509Store("TrustedPublisher", "CurrentUser")
        $store.Open("ReadWrite")
        $store.Add($cert)
        $store.Close()
        
        Write-Output "Certificate installed to current user store"
        Write-Output "COMPLETE: Process finished"
        
    }} catch {{
        Write-Output "ERROR: $($_.Exception.Message)"
        exit 1
    }}
    '''
    
    try:
        print("Creating certificate and signing (no admin required)...")
        result = subprocess.run([
            "powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_script
        ], capture_output=True, text=True)
        
        print("Result:")
        print("-" * 40)
        print(result.stdout)
        
        if result.stderr:
            print("\nWarnings:")
            print(result.stderr)
        
        return "COMPLETE" in result.stdout
        
    except Exception as e:
        print(f"Error: {e}")
        return False

def create_cert_and_sign_with_admin(exe_path, publisher_name="SKSami"):
    """Create certificate and sign with admin rights (better trust)"""
    
    abs_exe_path = os.path.abspath(exe_path)
    
    ps_script = f'''
    try {{
        # Check admin
        if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {{
            Write-Output "ERROR: Administrator privileges required"
            exit 1
        }}
        
        Write-Output "Creating certificate with admin privileges..."
        
        # Create certificate
        $cert = New-SelfSignedCertificate `
            -Type CodeSigningCert `
            -Subject "CN={publisher_name}" `
            -CertStoreLocation Cert:\\LocalMachine\\My `
            -NotAfter (Get-Date).AddYears(2) `
            -KeyUsage DigitalSignature
        
        Write-Output "Certificate created: $($cert.Subject)"
        
        # Sign executable
        $signature = Set-AuthenticodeSignature -FilePath "{abs_exe_path}" -Certificate $cert -TimestampServer "http://timestamp.digicert.com"
        Write-Output "Signing status: $($signature.Status)"
        
        # Install to machine-wide trusted stores
        $publisherStore = New-Object System.Security.Cryptography.X509Certificates.X509Store("TrustedPublisher", "LocalMachine")
        $publisherStore.Open("ReadWrite")
        $publisherStore.Add($cert)
        $publisherStore.Close()
        
        $rootStore = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", "LocalMachine")
        $rootStore.Open("ReadWrite")
        $rootStore.Add($cert)
        $rootStore.Close()
        
        # Add firewall rule while we have admin
        New-NetFirewallRule -DisplayName "BadminCAB - Allow" -Direction Inbound -Program "{abs_exe_path}" -Action Allow -Profile Any -ErrorAction SilentlyContinue
        
        Write-Output "SUCCESS: Certificate installed machine-wide and firewall configured"
        
    }} catch {{
        Write-Output "ERROR: $($_.Exception.Message)"
        exit 1
    }}
    '''
    
    try:
        print("Running with administrator privileges...")
        result = subprocess.run([
            "powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_script
        ], capture_output=True, text=True)
        
        print("Result:")
        print("-" * 40)
        print(result.stdout)
        
        if result.stderr:
            print("\nWarnings:")
            print(result.stderr)
        
        return "SUCCESS" in result.stdout
        
    except Exception as e:
        print(f"Error: {e}")
        return False

def run_as_admin():
    """Restart the script with admin privileges"""
    try:
        import ctypes
        if ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1) > 32:
            print("Restarting with administrator privileges...")
            sys.exit(0)
        else:
            print("Failed to restart with admin privileges")
            return False
    except:
        print("Could not restart with admin privileges")
        return False

def create_both_installers():
    """Create both regular and admin installers for distribution"""
    
    # Regular installer (works for most cases)
    regular_installer = '''@echo off
title BadminCAB Setup (Standard)
echo.
echo =======================================
echo   BadminCAB Setup (Standard)
echo =======================================
echo.
echo Setting up security certificate...

powershell -ExecutionPolicy Bypass -Command ^
"$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=SKSami' -CertStoreLocation Cert:\CurrentUser\My; ^
Set-AuthenticodeSignature -FilePath '%~dp0BadminCAB.exe' -Certificate $cert; ^
$store = New-Object System.Security.Cryptography.X509Certificates.X509Store('TrustedPublisher', 'CurrentUser'); ^
$store.Open('ReadWrite'); $store.Add($cert); $store.Close(); ^
Write-Output 'Setup completed successfully'"

echo.
echo Setup complete! BadminCAB.exe is now signed.
echo If you still see security warnings, try the Admin version.
pause
'''
    
    # Admin installer (full trust)
    admin_installer = '''@echo off
title BadminCAB Setup (Administrator)
echo.
echo ==========================================
echo   BadminCAB Setup (Administrator)
echo ==========================================
echo.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ERROR: Please run as Administrator
    echo Right-click this file and select "Run as administrator"
    pause
    exit /b 1
)

echo Setting up trusted certificate and firewall...

powershell -ExecutionPolicy Bypass -Command ^
"$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=SKSami' -CertStoreLocation Cert:\LocalMachine\My; ^
Set-AuthenticodeSignature -FilePath '%~dp0BadminCAB.exe' -Certificate $cert; ^
$pubStore = New-Object System.Security.Cryptography.X509Certificates.X509Store('TrustedPublisher', 'LocalMachine'); ^
$pubStore.Open('ReadWrite'); $pubStore.Add($cert); $pubStore.Close(); ^
$rootStore = New-Object System.Security.Cryptography.X509Certificates.X509Store('Root', 'LocalMachine'); ^
$rootStore.Open('ReadWrite'); $rootStore.Add($cert); $rootStore.Close(); ^
New-NetFirewallRule -DisplayName 'BadminCAB' -Direction Inbound -Program '%~dp0BadminCAB.exe' -Action Allow -Profile Any; ^
Write-Output 'Full setup completed - no security warnings should appear'"

echo.
echo ==========================================
echo        Setup Complete!
echo ==========================================
echo BadminCAB is now fully trusted and configured.
echo No security or firewall warnings should appear.
pause
'''
    
    with open("Setup_BadminCAB_Standard.bat", "w") as f:
        f.write(regular_installer)
    
    with open("Setup_BadminCAB_Admin.bat", "w") as f:
        f.write(admin_installer)
    
    print("Created two installer files:")
    print("1. Setup_BadminCAB_Standard.bat - Works without admin (most cases)")
    print("2. Setup_BadminCAB_Admin.bat - Requires admin (best results)")

if __name__ == "__main__":
    exe_path = r"dist\BadminCAB\BadminCAB.exe"
    
    if not os.path.exists(exe_path):
        print(f"Executable not found: {exe_path}")
        print("Build your application first with: pyinstaller --clean main.spec")
        sys.exit(1)
    
    is_admin = check_admin_rights()
    
    print("BadminCAB Firewall Publisher Fix")
    print("=" * 40)
    print(f"Current privileges: {'Administrator' if is_admin else 'Standard User'}")
    print()
    print("Choose an option:")
    print("1. Fix publisher (standard - no admin needed)")
    print("2. Fix publisher (admin - best results)")
    print("3. Create distribution installers")
    print("4. Restart as administrator")
    
    choice = input("\nEnter choice (1-4): ").strip()
    
    if choice == "1":
        print("\nUsing standard method (no admin required)...")
        success = create_cert_and_sign_no_admin(exe_path, "SKSami")
        if success:
            print("\n✓ SUCCESS: Publisher should now show as 'SKSami'")
            print("✓ Test by running BadminCAB.exe")
        else:
            print("\n✗ FAILED: Try the admin method or create installers")
            
    elif choice == "2":
        if is_admin:
            print("\nUsing administrator method...")
            success = create_cert_and_sign_with_admin(exe_path, "SKSami")
            if success:
                print("\n✓ SUCCESS: Full setup completed")
                print("✓ No security warnings should appear")
        else:
            print("\nNot running as administrator. Choose option 4 to restart with admin rights.")
            
    elif choice == "3":
        create_both_installers()
        print("\nDistribute these files with your BadminCAB.exe")
        print("Users can choose standard or admin setup based on their preference")
        
    elif choice == "4":
        if not is_admin:
            run_as_admin()
        else:
            print("Already running as administrator")
            
    else:
        print("Invalid choice")