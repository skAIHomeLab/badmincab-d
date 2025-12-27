####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

import smtplib
import logging
import socket
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

class EmailService:
    """Service for sending emails via SMTP"""
    
    def __init__(self):
        """Initialize email service"""
        self.smtp_server = None
        self.smtp_port = None
        self.sender_email = None
        self.sender_password = None
        self.sender_name = None
        self.email_enabled = False
        
        self._load_config()
    
    def _load_config(self):
        """Load email configuration"""
        try:
            from email_config import (
                SMTP_SERVER, SMTP_PORT, SENDER_EMAIL, SENDER_PASSWORD,
                SENDER_NAME, EMAIL_ENABLED
            )
            
            self.smtp_server = SMTP_SERVER
            self.smtp_port = SMTP_PORT
            self.sender_email = SENDER_EMAIL
            self.sender_password = SENDER_PASSWORD
            self.sender_name = SENDER_NAME
            self.email_enabled = EMAIL_ENABLED
            
            logging.info(f"Email config loaded - Server: {self.smtp_server}:{self.smtp_port}, Enabled: {self.email_enabled}")
            
        except Exception as e:
            logging.error(f"Error loading email config: {e}")
    
    def is_configured(self):
        """Check if email is properly configured"""
        configured = bool(self.email_enabled and self.sender_email and self.sender_password)
        logging.debug(f"Email configured: {configured} (enabled={self.email_enabled}, email={bool(self.sender_email)}, password={bool(self.sender_password)})")
        return configured
    
    def send_email(self, to_email, subject, body, is_html=False):
        """
        Send an email using OAuth2 for Outlook/Office365
        """
        if not self.is_configured():
            return False, "Email is not configured. Please configure email settings first."
        
        import base64
        
        logging.info(f"Attempting to send email to {to_email}")
        
        # Try OAuth2 first, then fall back to basic auth
        from email_config import SMTP_SERVERS
        servers_to_try = SMTP_SERVERS if SMTP_SERVERS else [{"server": self.smtp_server, "port": self.smtp_port}]
        
        last_error = ""
        
        for server_config in servers_to_try:
            server_addr = server_config["server"]
            port = server_config["port"]
            
            try:
                logging.info(f"Attempting connection to {server_addr}:{port}")
                
                socket.setdefaulttimeout(30)
                
                # Create message
                msg = MIMEMultipart('alternative')
                msg['From'] = f"{self.sender_name} <{self.sender_email}>"
                msg['To'] = to_email
                msg['Subject'] = subject
                msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
                
                if is_html:
                    msg.attach(MIMEText(body, 'html'))
                else:
                    msg.attach(MIMEText(body, 'plain'))
                
                logging.info("Message created successfully")
                
                # Connect to SMTP server
                logging.info(f"Connecting to SMTP server {server_addr}:{port}")
                server = smtplib.SMTP(server_addr, port, timeout=30)
                server.set_debuglevel(1)
                server.ehlo()
                
                logging.info("Starting TLS...")
                server.starttls()
                server.ehlo()
                
                # Try AUTH LOGIN first
                logging.info(f"Attempting AUTH LOGIN for {self.sender_email}")
                try:
                    server.login(self.sender_email, self.sender_password)
                    logging.info("Login successful")
                except smtplib.SMTPAuthenticationError as auth_err:
                    # If basic auth fails, try with docmd
                    if "5.7.139" in str(auth_err) or "basic authentication is disabled" in str(auth_err).lower():
                        logging.warning("Basic auth disabled, account needs OAuth2 or SMTP AUTH enabled")
                        server.quit()
                        last_error = "Basic authentication is disabled for this account. Please enable SMTP AUTH in your Microsoft account settings, or use OAuth2."
                        continue
                    else:
                        raise
                
                logging.info("Sending message...")
                server.send_message(msg)
                server.quit()
                
                logging.info(f"✅ Email sent successfully to {to_email}")
                return True, f"Email sent successfully to {to_email}"
                
            except smtplib.SMTPAuthenticationError as e:
                last_error = f"Authentication failed: {str(e)}"
                logging.error(f"❌ Auth error: {e}")
                try:
                    server.quit()
                except:
                    pass
                continue
                
            except Exception as e:
                last_error = f"Error: {str(e)}"
                logging.error(f"❌ Error on {server_addr}:{port}: {e}")
                continue
        
        return False, last_error
    
    def send_statement(self, player_name, to_email, statement_text):
        """
        Send account statement via email
        
        Args:
            player_name: Player name
            to_email: Recipient email
            statement_text: Statement content (plain text)
        
        Returns:
            tuple: (success, message)
        """
        subject = f"BadminCAB - Account Statement for {player_name}"
        
        body = f"""Hello {player_name},

Please find your BadminCAB account statement below:

{statement_text}

---
This is an automated statement from BadminCAB
For queries, please contact your club administrator

Sent: {datetime.now().strftime('%d %B %Y at %I:%M %p')}
"""
        
        return self.send_email(to_email, subject, body, is_html=False)
    
    def send_payment_confirmation(self, player_name, to_email, amount, new_balance):
        """
        Send payment confirmation email
        
        Args:
            player_name: Player name
            to_email: Recipient email
            amount: Payment amount
            new_balance: Updated balance after payment
        
        Returns:
            tuple: (success, message)
        """
        subject = f"BadminCAB - Payment Received"
        
        body = f"""Hello {player_name},

Thank you for your payment!

Payment Received: ${amount:.2f}
Your Updated Balance: ${new_balance:.2f}

If you have any questions, please contact your club administrator.

---
This is an automated confirmation from BadminCAB
Sent: {datetime.now().strftime('%d %B %Y at %I:%M %p')}
"""
        
        return self.send_email(to_email, subject, body, is_html=False)
    
    def test_connection(self):
        """
        Test email connection with detailed logging
        
        Returns:
            tuple: (success, message)
        """
        if not self.sender_email or not self.sender_password:
            return False, "Email credentials not configured"
        
        logging.info("=" * 60)
        logging.info("TESTING EMAIL CONNECTION")
        logging.info("=" * 60)
        logging.info(f"Sender email: {self.sender_email}")
        logging.info(f"Password set: {bool(self.sender_password)}")
        logging.info(f"Password length: {len(self.sender_password) if self.sender_password else 0}")
        
        from email_config import SMTP_SERVERS
        servers_to_try = SMTP_SERVERS if SMTP_SERVERS else [{"server": self.smtp_server, "port": self.smtp_port}]
        
        logging.info(f"Will try {len(servers_to_try)} server(s)")
        
        last_error = ""
        
        for idx, server_config in enumerate(servers_to_try, 1):
            server_addr = server_config["server"]
            port = server_config["port"]
            
            logging.info(f"\n--- Attempt {idx}/{len(servers_to_try)}: {server_addr}:{port} ---")
            
            try:
                socket.setdefaulttimeout(30)
                
                logging.info(f"Creating SMTP connection...")
                server = smtplib.SMTP(server_addr, port, timeout=30)
                
                # Enable verbose debug
                server.set_debuglevel(2)
                
                logging.info("Sending EHLO...")
                ehlo_response = server.ehlo()
                logging.info(f"EHLO response: {ehlo_response}")
                
                logging.info("Starting TLS...")
                tls_response = server.starttls()
                logging.info(f"TLS response: {tls_response}")
                
                logging.info("Sending EHLO after TLS...")
                ehlo_response2 = server.ehlo()
                logging.info(f"EHLO response: {ehlo_response2}")
                
                logging.info(f"Attempting login for {self.sender_email}")
                server.login(self.sender_email, self.sender_password)
                
                logging.info("✅ Login successful!")
                server.quit()
                
                success_msg = f"✅ Connection successful to {server_addr}:{port}"
                logging.info("=" * 60)
                logging.info(success_msg)
                logging.info("=" * 60)
                return True, success_msg
            
            except smtplib.SMTPAuthenticationError as e:
                last_error = f"Authentication failed on {server_addr}:{port}. Error: {str(e)}"
                logging.error(f"❌ {last_error}")
                logging.error("Possible causes:")
                logging.error("  1. Incorrect email or password")
                logging.error("  2. App password not generated (must use app password, not regular password)")
                logging.error("  3. 2FA enabled but app password not created")
                logging.error("  4. Account security settings blocking access")
                try:
                    server.quit()
                except:
                    pass
                continue
            
            except socket.timeout:
                last_error = f"Connection timeout on {server_addr}:{port}"
                logging.error(f"❌ {last_error}")
                continue
            
            except Exception as e:
                last_error = f"Connection error on {server_addr}:{port}: {str(e)}"
                logging.error(f"❌ {last_error}")
                logging.exception("Full exception:")
                continue
        
        fail_msg = f"❌ All connection attempts failed. Last error: {last_error}"
        logging.error("=" * 60)
        logging.error(fail_msg)
        logging.error("=" * 60)
        return False, fail_msg

# Global instance
email_service = EmailService()


# TROUBLESHOOTING GUIDE FOR EMAIL ISSUES:
# ========================================
# 
# 1. AUTHENTICATION ERRORS:
#    - You MUST use an App Password, not your regular Outlook password
#    - Generate app password at: https://account.microsoft.com/security
#    - Under "Advanced security options" → "App passwords"
#    
# 2. CONNECTION TIMEOUT:
#    - Check firewall settings
#    - Try different SMTP servers (outlook.office365.com, smtp-mail.outlook.com)
#    
# 3. TLS ERRORS:
#    - Ensure port 587 is used (not 465 or 25)
#    - Make sure TLS 1.2+ is enabled on your system
#    
# 4. VERIFY YOUR EMAIL CONFIG:
#    - Check email_config.json exists in _internal folder
#    - Verify email address is correct (no typos)
#    - Verify app password was copied correctly (no spaces)
#
# 5. TEST FROM COMMAND LINE:
#    Run these commands to test manually:
#    
#    python
#    >>> from email_service import email_service
#    >>> email_service.test_connection()
#    
#    This will show detailed debug output