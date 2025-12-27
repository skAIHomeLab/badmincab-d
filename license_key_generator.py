####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

#!/usr/bin/env python3

"""
License Generator for BadminCAB - Vendor Tool
Generate license tokens for customers based on their Machine ID
"""

import jwt
from datetime import datetime, timedelta
import sys

class BadminCABLicenseGenerator:
    def __init__(self):
        # This MUST match the secret_key in license_manager.py
        self.secret_key = "BadminCAB-Oodi-Vilayadu-Paappa"
        
        # Your generic trial key (customers need this to activate trial)
        self.TRIAL_KEY = "TRIAL-2025-BADMINCAB"
    
    def generate_trial_license(self, machine_id):
        """Generate a 30-day trial license for a specific machine"""
        payload = {
            'license_type': 'trial',
            'machine_id': machine_id,
            'issued_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(days=30)).isoformat(),
            'features': ['basic_allocation', 'manual_assignment', 'timer'],
            'max_players': 50,
            'max_courts': 10,
            'license_key': 'TRIAL'
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm='HS256')
        return token
    
    def generate_full_license(self, machine_id, days_valid=365, max_players=100, max_courts=20):
        """Generate a full license for a specific machine"""
        payload = {
            'license_type': 'full',
            'machine_id': machine_id,
            'issued_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(days=days_valid)).isoformat(),
            'features': ['basic_allocation', 'manual_assignment', 'timer'],
            'max_players': max_players,
            'max_courts': max_courts,
            'license_key': 'FULL'
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm='HS256')
        return token
    
    def save_license_to_file(self, token, machine_id, license_type):
        """Save license token to a file"""
        filename = f'license_{machine_id}_{license_type}.txt'
        with open(filename, 'w') as f:
            f.write(token)
        print(f"\nLicense saved to: {filename}")
        print("Send this file to the customer or copy the token above.")

def main():
    print("="*60)
    print("BadminCAB License Generator - Vendor Tool")
    print("="*60)
    
    generator = BadminCABLicenseGenerator()
    
    print(f"\n*** GENERIC TRIAL KEY ***")
    print(f"Give this key to customers for 30-day trial:")
    print(f"  {generator.TRIAL_KEY}")
    print(f"They enter this on the license activation screen.")
    print("="*60)
    
    while True:
        print("\n\nOptions:")
        print("1. Generate Full License for a Machine ID")
        print("2. Generate Trial License for a Machine ID (if needed)")
        print("3. View Generic Trial Key")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            print("\n--- Generate Full License ---")
            machine_id = input("Enter customer's Machine ID: ").strip()
            
            if not machine_id:
                print("Error: Machine ID cannot be empty")
                continue
            
            days = input("Enter validity period in days (default 365): ").strip()
            days = int(days) if days.isdigit() else 365
            
            max_players = input("Enter max players (default 100): ").strip()
            max_players = int(max_players) if max_players.isdigit() else 100
            
            max_courts = input("Enter max courts (default 20): ").strip()
            max_courts = int(max_courts) if max_courts.isdigit() else 20
            
            token = generator.generate_full_license(machine_id, days, max_players, max_courts)
            
            print("\n" + "="*60)
            print("FULL LICENSE GENERATED")
            print("="*60)
            print(f"Machine ID: {machine_id}")
            print(f"Valid for: {days} days")
            print(f"Max Players: {max_players}")
            print(f"Max Courts: {max_courts}")
            print("\nLicense Token (send this to customer):")
            print("-"*60)
            print(token)
            print("-"*60)
            
            save = input("\nSave to file? (y/n): ").strip().lower()
            if save == 'y':
                generator.save_license_to_file(token, machine_id, 'full')
            
            print("\n*** INSTRUCTIONS FOR CUSTOMER ***")
            print("1. Copy the entire license token above")
            print("2. Paste it into the license activation screen")
            print("3. Click 'Activate License'")
        
        elif choice == '2':
            print("\n--- Generate Trial License ---")
            print("NOTE: Usually customers use the generic trial key.")
            print("Only generate machine-specific trial if needed.")
            machine_id = input("Enter customer's Machine ID: ").strip()
            
            if not machine_id:
                print("Error: Machine ID cannot be empty")
                continue
            
            token = generator.generate_trial_license(machine_id)
            
            print("\n" + "="*60)
            print("TRIAL LICENSE GENERATED (30 days)")
            print("="*60)
            print(f"Machine ID: {machine_id}")
            print("\nLicense Token (send this to customer):")
            print("-"*60)
            print(token)
            print("-"*60)
            
            save = input("\nSave to file? (y/n): ").strip().lower()
            if save == 'y':
                generator.save_license_to_file(token, machine_id, 'trial')
        
        elif choice == '3':
            print("\n" + "="*60)
            print("GENERIC TRIAL KEY")
            print("="*60)
            print(f"\n{generator.TRIAL_KEY}")
            print("\nShare this key with customers for 30-day trial.")
            print("They enter it on the license activation screen.")
        
        elif choice == '4':
            print("\nGoodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExiting...")
        sys.exit(0)