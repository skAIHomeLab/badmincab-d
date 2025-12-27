#!/usr/bin/env python3
"""
BadminCAB Email Connection Diagnostic Tool
Run this to test your email settings before using in the app
"""

import smtplib
import socket
import sys

def test_smtp_connection(email, password, server, port):
    """Test SMTP connection with detailed output"""
    print(f"\n{'='*60}")
    print(f"Testing: {server}:{port}")
    print(f"Email: {email}")
    print(f"{'='*60}\n")
    
    try:
        print(f"[1/6] Setting timeout to 15 seconds...")
        socket.setdefaulttimeout(15)
        
        print(f"[2/6] Connecting to {server}:{port}...")
        server_obj = smtplib.SMTP(server, port, timeout=15)
        server_obj.set_debuglevel(1)  # Enable verbose debug output
        
        print(f"\n[3/6] Sending EHLO...")
        server_obj.ehlo()
        
        print(f"\n[4/6] Starting TLS encryption...")
        server_obj.starttls()
        
        print(f"\n[5/6] Sending EHLO again after TLS...")
        server_obj.ehlo()
        
        print(f"\n[6/6] Attempting login...")
        print(f"Email: {email}")
        print(f"Password: {'*' * len(password)} (hidden)")
        
        server_obj.login(email, password)
        
        print(f"\n{'='*60}")
        print(f"✅ SUCCESS! Connection works with {server}:{port}")
        print(f"{'='*60}\n")
        
        server_obj.quit()
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        print(f"\n{'='*60}")
        print(f"❌ AUTHENTICATION FAILED")
        print(f"{'='*60}")
        print(f"Error: {e}")
        print(f"\nCommon causes:")
        print(f"1. Not using App Password (must use app-specific password)")
        print(f"2. Two-Factor Authentication not enabled on Microsoft account")
        print(f"3. Wrong email or password")
        print(f"4. SMTP AUTH disabled by organization (for Office 365 accounts)")
        print(f"\nTo fix:")
        print(f"1. Go to: https://account.microsoft.com/security")
        print(f"2. Enable Two-Factor Authentication")
        print(f"3. Create App Password under 'App passwords'")
        print(f"4. Use the 16-character app password (not your regular password)")
        return False
        
    except socket.timeout:
        print(f"\n{'='*60}")
        print(f"❌ CONNECTION TIMEOUT")
        print(f"{'='*60}")
        print(f"The connection timed out after 15 seconds.")
        print(f"\nCommon causes:")
        print(f"1. Firewall blocking port {port}")
        print(f"2. Corporate network blocking SMTP")
        print(f"3. Internet connection issue")
        print(f"4. Server is down (check https://status.office.com)")
        print(f"\nTo fix:")
        print(f"1. Check Windows Firewall settings")
        print(f"2. Try from a different network")
        print(f"3. Contact your IT department if on corporate network")
        return False
        
    except socket.error as e:
        print(f"\n{'='*60}")
        print(f"❌ CONNECTION ERROR")
        print(f"{'='*60}")
        print(f"Error: {e}")
        print(f"\nCommon causes:")
        print(f"1. Port {port} is blocked")
        print(f"2. Firewall or antivirus blocking connection")
        print(f"3. No internet connection")
        print(f"\nTo fix:")
        print(f"1. Check your internet connection")
        print(f"2. Temporarily disable firewall/antivirus")
        print(f"3. Try: telnet {server} {port}")
        return False
        
    except Exception as e:
        print(f"\n{'='*60}")
        print(f"❌ UNEXPECTED ERROR")
        print(f"{'='*60}")
        print(f"Error: {type(e).__name__}: {e}")
        return False


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║  BadminCAB Email Connection Diagnostic Tool                 ║
║  Version 27                                                  ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    # Get credentials
    print("Enter your email credentials:")
    print("(Note: Use your APP PASSWORD, not your regular password)")
    print()
    
    email = input("Email address (e.g., user@outlook.com): ").strip()
    password = input("App Password (16 characters): ").strip()
    
    if not email or not password:
        print("\n❌ Email and password are required!")
        sys.exit(1)
    
    # Remove spaces from password if any
    password = password.replace(" ", "")
    
    print(f"\nYou entered:")
    print(f"  Email: {email}")
    print(f"  Password length: {len(password)} characters")
    
    if len(password) != 16:
        print(f"\n⚠️  WARNING: App Password should be 16 characters!")
        print(f"  You entered {len(password)} characters.")
        print(f"  Make sure you're using an App Password from Microsoft Security settings.")
        proceed = input("\nContinue anyway? (y/n): ").strip().lower()
        if proceed != 'y':
            sys.exit(0)
    
    # List of servers to test
    servers = [
        ("smtp-mail.outlook.com", 587),
        ("smtp.office365.com", 587),
        ("outlook.office365.com", 587)
    ]
    
    print("\n" + "="*60)
    print("TESTING SMTP SERVERS")
    print("="*60)
    
    success_count = 0
    working_servers = []
    
    for server, port in servers:
        if test_smtp_connection(email, password, server, port):
            success_count += 1
            working_servers.append(f"{server}:{port}")
            print(f"\n✅ This configuration works! You can use: {server}:{port}")
            break  # Stop after first success
        else:
            print(f"\n❌ Failed with {server}:{port}")
            print("Trying next server...\n")
    
    # Final summary
    print("\n" + "="*60)
    print("DIAGNOSTIC SUMMARY")
    print("="*60)
    
    if success_count > 0:
        print(f"\n✅ SUCCESS! Found {success_count} working configuration(s):")
        for server in working_servers:
            print(f"   • {server}")
        print(f"\n✅ You can now use these settings in BadminCAB")
        print(f"\n📧 Email Configuration:")
        print(f"   Email: {email}")
        print(f"   Password: (your 16-character app password)")
        print(f"   Server: {working_servers[0]}")
        
    else:
        print(f"\n❌ FAILED: Could not connect with any server")
        print(f"\n🔍 Troubleshooting Steps:")
        print(f"\n1. Verify Two-Factor Authentication:")
        print(f"   • Go to: https://account.microsoft.com/security")
        print(f"   • Ensure 2FA is ENABLED")
        print(f"\n2. Generate New App Password:")
        print(f"   • In security settings, find 'App passwords'")
        print(f"   • Click 'Create a new app password'")
        print(f"   • Copy the 16-character password EXACTLY")
        print(f"\n3. Check Account Type:")
        print(f"   • Personal accounts (@outlook.com, @hotmail.com): Should work")
        print(f"   • Work/School accounts: May need IT approval")
        print(f"\n4. Network Check:")
        print(f"   • Ensure port 587 is not blocked")
        print(f"   • Try from a different network")
        print(f"   • Check: https://status.office.com")
        print(f"\n5. Contact Support:")
        print(f"   • Share the error messages above")
        print(f"   • Mention your email provider")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting...")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
