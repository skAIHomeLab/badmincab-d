####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added comprehensive accounts management system, updated Py3.13 Pyinstaller6.17
####################################################################################################################################
# email_config.py
# BadminCAB Email Configuration


import os
import json
from pathlib import Path

# Default SMTP Configuration for Outlook
# Multiple servers to try - will attempt in order
SMTP_SERVERS = [
    {"server": "smtp-mail.outlook.com", "port": 587},
    {"server": "smtp.office365.com", "port": 587},
    {"server": "outlook.office365.com", "port": 587}
]

# Default (will be overridden from config if exists)
SMTP_SERVER = "smtp-mail.outlook.com"
SMTP_PORT = 587
SENDER_EMAIL = ""  # Will be loaded from config file if exists
SENDER_PASSWORD = ""  # Will be loaded from config file if exists
SENDER_NAME = "BadminCAB Accounts"
EMAIL_SUBJECT_PREFIX = "BadminCAB - "
EMAIL_ENABLED = False  # Will be set to True when valid credentials are configured

EMAIL_FOOTER = """
---
This is an automated statement from BadminCAB
For queries, please contact your club administrator
"""

# Email Templates
EMAIL_TEMPLATES = {
    'statement': {
        'subject': 'Account Statement',
        'body_template': '''Hello {player_name},

Please find your BadminCAB account statement below:

{statement_content}

{footer}
'''
    },
    'payment_received': {
        'subject': 'Payment Received',
        'body_template': '''Hello {player_name},

Thank you for your payment of ${amount:.2f}.

Your updated balance: ${balance:.2f}

{footer}
'''
    }
}

def get_config_file_path():
    """Get path to email config file"""
    import sys
    
    if getattr(sys, 'frozen', False):
        # Frozen mode - check multiple locations
        exe_dir = os.path.dirname(sys.executable)
        
        # Try _internal first
        internal_path = os.path.join(exe_dir, '_internal', 'email_config.json')
        if os.path.exists(internal_path):
            return internal_path
        
        # Try bin folder
        bin_path = os.path.join(exe_dir, 'bin', 'email_config.json')
        if os.path.exists(bin_path):
            return bin_path
        
        # Try root folder
        root_path = os.path.join(exe_dir, 'email_config.json')
        if os.path.exists(root_path):
            return root_path
        
        # Default to _internal
        return os.path.join(exe_dir, '_internal', 'email_config.json')
    else:
        # Development mode - current directory
        return os.path.join(os.path.abspath("."), 'email_config.json')

def load_email_config():
    """Load email configuration from file"""
    global SENDER_EMAIL, SENDER_PASSWORD, EMAIL_ENABLED
    
    config_file = get_config_file_path()
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
                
            SENDER_EMAIL = config.get('sender_email', '')
            SENDER_PASSWORD = config.get('sender_password', '')
            
            # Enable email if both credentials are set
            if SENDER_EMAIL and SENDER_PASSWORD:
                EMAIL_ENABLED = True
                return True, "Email configuration loaded successfully"
            else:
                return False, "Email credentials not configured"
        
        except Exception as e:
            return False, f"Error loading email config: {e}"
    
    return False, "Email config file not found"

def save_email_config(sender_email, sender_password):
    """Save email configuration to file"""
    global SENDER_EMAIL, SENDER_PASSWORD, EMAIL_ENABLED
    
    config_file = get_config_file_path()
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(config_file), exist_ok=True)
    
    config = {
        'sender_email': sender_email,
        'sender_password': sender_password,
        'smtp_server': SMTP_SERVER,
        'smtp_port': SMTP_PORT
    }
    
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=4)
        
        # Update global variables
        SENDER_EMAIL = sender_email
        SENDER_PASSWORD = sender_password
        EMAIL_ENABLED = bool(sender_email and sender_password)
        
        return True, "Email configuration saved successfully"
    
    except Exception as e:
        return False, f"Error saving email config: {e}"

def test_email_connection(sender_email=None, sender_password=None):
    """Test email connection with provided or saved credentials"""
    import smtplib
    import socket
    
    # Use provided credentials or fall back to saved ones
    email = sender_email or SENDER_EMAIL
    password = sender_password or SENDER_PASSWORD
    
    if not email or not password:
        return False, "Email credentials not provided"
    
    # Try multiple server configurations
    servers_to_try = SMTP_SERVERS if 'SMTP_SERVERS' in globals() else [{"server": SMTP_SERVER, "port": SMTP_PORT}]
    
    last_error = ""
    
    for server_config in servers_to_try:
        server_addr = server_config["server"]
        port = server_config["port"]
        
        try:
            print(f"[DEBUG] Trying {server_addr}:{port}")
            
            # Set timeout
            socket.setdefaulttimeout(15)
            
            # Connect to SMTP server
            server = smtplib.SMTP(server_addr, port, timeout=15)
            server.set_debuglevel(1)  # Enable debug output
            
            # Say hello
            server.ehlo()
            
            # Start TLS
            print(f"[DEBUG] Starting TLS...")
            server.starttls()
            
            # Say hello again after TLS
            server.ehlo()
            
            # Try to login
            print(f"[DEBUG] Attempting login for {email}")
            server.login(email, password)
            
            # Success!
            server.quit()
            
            print(f"[DEBUG] Success with {server_addr}:{port}")
            return True, f"Email connection successful ({server_addr}:{port})"
        
        except smtplib.SMTPAuthenticationError as e:
            last_error = f"Authentication failed on {server_addr}:{port}. Please check your email and app password."
            print(f"[DEBUG] Auth error: {e}")
            try:
                server.quit()
            except:
                pass
            continue
            
        except smtplib.SMTPException as e:
            last_error = f"SMTP error on {server_addr}:{port}: {str(e)}"
            print(f"[DEBUG] SMTP error: {e}")
            try:
                server.quit()
            except:
                pass
            continue
            
        except socket.timeout:
            last_error = f"Connection timeout on {server_addr}:{port}. Check your internet connection."
            print(f"[DEBUG] Timeout")
            continue
            
        except Exception as e:
            last_error = f"Connection error on {server_addr}:{port}: {str(e)}"
            print(f"[DEBUG] General error: {e}")
            continue
    
    # If we get here, all servers failed
    return False, f"All connection attempts failed. Last error: {last_error}"

def get_email_config():
    """Get current email configuration status"""
    return {
        'smtp_server': SMTP_SERVER,
        'smtp_port': SMTP_PORT,
        'sender_email': SENDER_EMAIL,
        'sender_name': SENDER_NAME,
        'email_enabled': EMAIL_ENABLED,
        'has_password': bool(SENDER_PASSWORD)
    }

# Load configuration on module import
load_email_config()