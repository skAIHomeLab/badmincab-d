####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

import jwt
import json
import os
import sys
from datetime import datetime, timedelta
import hashlib
import platform
import uuid
import base64

class LicenseManager:
    def __init__(self):
        self.bin_path = self.get_bin_path()
        self.license_file = os.path.join(self.bin_path, "license.jwt")
        self.license_history_file = os.path.join(self.bin_path, "sarithiram.urimum")
        self.machine_id = self.get_machine_id()
        
        # Ensure bin directory exists
        os.makedirs(self.bin_path, exist_ok=True)
        
        # Your licensing server URL (replace with actual server)
        self.license_server_url = "https://your-license-server.com"
        
        # Simple secret key for JWT (in production, use proper RSA keys)
        self.secret_key = "BadminCAB-Oodi-Vilayadu-Paappa"
    
    def get_bin_path(self):
        """Get _internal folder path for both dev and frozen"""
        if getattr(sys, 'frozen', False):
            # PyInstaller 6.x uses _internal
            exe_dir = os.path.dirname(sys.executable)
            internal_path = os.path.join(exe_dir, '_internal')
            
            # Fallback to bin for compatibility
            if not os.path.exists(internal_path):
                internal_path = os.path.join(exe_dir, 'bin')
            
            return internal_path
        else:
            # Development mode - use current directory
            return os.path.abspath(".")
    
    def get_machine_id(self):
        """Generate unique machine identifier"""
        # Combine multiple hardware identifiers
        machine_uuid = str(uuid.getnode())  # MAC address
        platform_info = platform.platform()
        processor_info = platform.processor() if platform.processor() else "unknown"
        
        combined = f"{machine_uuid}-{platform_info}-{processor_info}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
    
    def _encode_history(self, history_data):
        """Encode history data to make it less obvious"""
        json_str = json.dumps(history_data)
        # Base64 encode and add some obfuscation
        encoded = base64.b64encode(json_str.encode()).decode()
        # Add a fake header to make it look like a data file
        obfuscated = f"URIMUM_V1.2_{encoded}_SARITHIRAM"
        return obfuscated
    
    def _decode_history(self, obfuscated_data):
        """Decode the obfuscated history data"""
        try:
            # Remove fake header
            if obfuscated_data.startswith("URIMUM_V1.2_") and obfuscated_data.endswith("_SARITHIRAM"):
                encoded = obfuscated_data[12:-11]  # Remove prefix and suffix
                decoded = base64.b64decode(encoded).decode()
                return json.loads(decoded)
            return None
        except:
            return None
    
    def record_license_usage(self, license_type):
        """Record that a license has been used on this machine"""
        history = {
            'machine_id': self.machine_id,
            'first_license_date': datetime.utcnow().isoformat(),
            'license_types_used': [license_type]
        }
        
        # Load existing history if available
        if os.path.exists(self.license_history_file):
            try:
                with open(self.license_history_file, 'r') as f:
                    obfuscated = f.read()
                    existing = self._decode_history(obfuscated)
                    if existing and 'license_types_used' in existing:
                        if license_type not in existing['license_types_used']:
                            existing['license_types_used'].append(license_type)
                        history = existing
            except:
                pass
        
        # Save updated history (obfuscated)
        try:
            obfuscated = self._encode_history(history)
            
            # Ensure bin directory exists
            os.makedirs(os.path.dirname(self.license_history_file), exist_ok=True)
            
            with open(self.license_history_file, 'w') as f:
                f.write(obfuscated)
            
            # Make file hidden on Windows
            if os.name == 'nt':
                try:
                    import ctypes
                    ctypes.windll.kernel32.SetFileAttributesW(self.license_history_file, 0x02)
                except:
                    pass
        except Exception as e:
            # Fail silently if we can't write history
            pass
    
    def has_had_license_before(self):
        """Check if this machine has ever had a license"""
        if not os.path.exists(self.license_history_file):
            return False
        
        try:
            with open(self.license_history_file, 'r') as f:
                obfuscated = f.read()
                history = self._decode_history(obfuscated)
                if history:
                    return bool(history.get('license_types_used'))
                return False
        except:
            return False
    
    def can_use_trial(self):
        """Check if trial license can be activated"""
        # If there's any license history, trial cannot be used
        return not self.has_had_license_before()
    
    def generate_trial_license(self, trial_days=7):
        """Generate a trial license for offline use"""
        payload = {
            'license_type': 'trial',
            'machine_id': self.machine_id,
            'issued_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(days=trial_days)).isoformat(),
            'features': ['basic_allocation', 'manual_assignment', 'timer'],
            'max_players': 50,
            'max_courts': 10
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm='HS256')
        
        try:
            # Ensure bin directory exists
            os.makedirs(os.path.dirname(self.license_file), exist_ok=True)
            
            with open(self.license_file, 'w') as f:
                f.write(token)
            return token
        except Exception as e:
            print(f"Error writing license file: {e}")
            return None
    
    def validate_license(self):
        """Validate existing license"""
        if not os.path.exists(self.license_file):
            return {'valid': False, 'error': 'No license found', 'expired': False}
        
        try:
            with open(self.license_file, 'r') as f:
                token = f.read().strip()
            
            if not token:
                return {'valid': False, 'error': 'Empty license file', 'expired': False}
            
            # Decode and verify JWT using the secret key
            try:
                payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            except jwt.InvalidTokenError as e:
                return {'valid': False, 'error': f'Invalid license token', 'expired': False}
            
            # Check expiration
            expires_at = datetime.fromisoformat(payload['expires_at'])
            if datetime.utcnow() > expires_at:
                # License has expired - record this in history
                self.record_license_usage(payload.get('license_type', 'unknown'))
                return {
                    'valid': False, 
                    'error': 'License expired', 
                    'expired': True,
                    'expired_date': expires_at,
                    'license_type': payload.get('license_type')
                }
            
            # Check machine ID
            if payload.get('machine_id') != self.machine_id:
                return {'valid': False, 'error': 'License not valid for this machine', 'expired': False}
            
            # Record successful license usage
            self.record_license_usage(payload.get('license_type', 'unknown'))
            
            # Calculate remaining days
            remaining_time = expires_at - datetime.utcnow()
            remaining_days = max(0, remaining_time.days)
            
            return {
                'valid': True,
                'license_type': payload.get('license_type'),
                'expires_at': expires_at,
                'remaining_days': remaining_days,
                'features': payload.get('features', []),
                'max_players': payload.get('max_players', 50),
                'max_courts': payload.get('max_courts', 10),
                'expired': False
            }
            
        except Exception as e:
            return {'valid': False, 'error': f'License validation error: {str(e)}', 'expired': False}
    
    def request_trial_license(self):
        """Request trial license - requires generic trial key"""
        # Trial is not automatically generated - user must enter the generic trial key
        return {'success': False, 'error': 'Please enter the trial key provided by BadminPorul'}
    
    def activate_license(self, license_key):
        """Activate license with provided key"""
        try:
            # Check if it's the generic trial key
            GENERIC_TRIAL_KEY = "TRIAL-2025-BADMINCAB"
            
            if license_key.upper().replace('-', '').replace(' ', '') == GENERIC_TRIAL_KEY.replace('-', ''):
                # Check if trial can be activated
                if not self.can_use_trial():
                    return {
                        'success': False, 
                        'error': 'Trial license cannot be activated. This machine has already used a license. Please contact BadminPorul for a new license.'
                    }
                
                # Generate 30-day trial license
                payload = {
                    'license_type': 'trial',
                    'machine_id': self.machine_id,
                    'issued_at': datetime.utcnow().isoformat(),
                    'expires_at': (datetime.utcnow() + timedelta(days=30)).isoformat(),
                    'features': ['basic_allocation', 'manual_assignment', 'timer'],
                    'max_players': 50,
                    'max_courts': 10,
                    'license_key': 'TRIAL'
                }
                
                # Save the trial license
                token = jwt.encode(payload, self.secret_key, algorithm='HS256')
                
                # Ensure bin directory exists
                os.makedirs(os.path.dirname(self.license_file), exist_ok=True)
                
                with open(self.license_file, 'w') as f:
                    f.write(token)
                
                # Record trial usage
                self.record_license_usage('trial')
                
                return {'success': True, 'message': 'Trial license activated (30 days)'}
            else:
                # Assume it's a full license file content (JWT token)
                # User pastes the entire token you send them
                try:
                    # Try to decode as JWT token
                    decoded = jwt.decode(license_key, self.secret_key, algorithms=['HS256'])
                    
                    # Verify machine ID matches
                    if decoded.get('machine_id') != self.machine_id:
                        return {'success': False, 'error': 'This license is for a different machine'}
                    
                    # Check if license is already expired
                    expires_at = datetime.fromisoformat(decoded['expires_at'])
                    if datetime.utcnow() > expires_at:
                        return {'success': False, 'error': 'This license has already expired. Please contact BadminPorul for a new license.'}
                    
                    # If valid, save it
                    # Ensure bin directory exists
                    os.makedirs(os.path.dirname(self.license_file), exist_ok=True)
                    
                    with open(self.license_file, 'w') as f:
                        f.write(license_key)
                    
                    # Record license usage
                    self.record_license_usage(decoded.get('license_type', 'full'))
                    
                    return {'success': True, 'message': 'License activated successfully'}
                    
                except jwt.InvalidTokenError:
                    # Not a valid JWT, treat as error
                    return {'success': False, 'error': 'Invalid license token format. Please ensure you copied the complete token.'}
            
        except Exception as e:
            return {'success': False, 'error': f'Activation failed: {str(e)}'}
                
    def check_feature_permission(self, feature):
        """Check if a specific feature is allowed"""
        license_info = self.validate_license()
        if not license_info['valid']:
            return True  # Allow features during development/testing
        
        return feature in license_info.get('features', [])
    
    def get_license_status(self):
        """Get comprehensive license status"""
        license_info = self.validate_license()
        
        status = {
            'machine_id': self.machine_id,
            'license_file_exists': os.path.exists(self.license_file),
            'license_file_path': self.license_file,
            'license_info': license_info,
            'can_use_trial': self.can_use_trial(),
            'has_had_license': self.has_had_license_before()
        }
        
        return status