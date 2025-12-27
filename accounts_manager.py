####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

import csv
import os
import sys
from datetime import datetime, timedelta
from collections import defaultdict
import logging
import json

class AccountsManager:
    def __init__(self, base_path):
        self.base_path = base_path
        
        # Use proper path resolution for both dev and frozen modes
        if getattr(sys, 'frozen', False):
            # Frozen mode - use _internal folder
            exe_dir = os.path.dirname(sys.executable)
            self.internal_path = os.path.join(exe_dir, '_internal')
            
            # Fallback for compatibility
            if not os.path.exists(self.internal_path):
                self.internal_path = os.path.join(exe_dir, 'bin')
            
            # Players file in _internal/static for frozen
            self.players_file = os.path.join(self.internal_path, 'static', 'Players.csv')
        else:
            # Dev mode - use base path
            self.internal_path = base_path
            # Players file in static for dev
            self.players_file = os.path.join(base_path, 'static', 'Players.csv')
        
        # Accounts data files
        self.accounts_file = os.path.join(self.internal_path, 'player_accounts.csv')
        self.transactions_file = os.path.join(self.internal_path, 'transactions.csv')
        self.subscriptions_file = os.path.join(self.internal_path, 'subscriptions.csv')
        self.purchases_file = os.path.join(self.internal_path, 'shared_purchases.csv')
        
        logging.debug(f"AccountsManager initialized - Bin path: {self.internal_path}")
        
        # Initialize all account files
        self._initialize_account_files()
    
    def _initialize_account_files(self):
        """Create account files if they don't exist"""
        os.makedirs(self.internal_path, exist_ok=True)
        
        # Player Accounts file
        if not os.path.exists(self.accounts_file):
            with open(self.accounts_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['player_name', 'total_charges', 'total_payments', 'outstanding_balance', 
                               'last_updated', 'notes'])
        
        # Transactions file
        if not os.path.exists(self.transactions_file):
            with open(self.transactions_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['transaction_id', 'player_name', 'date', 'type', 'category', 
                               'amount', 'description', 'session_date', 'status'])
        
        # Subscriptions file (for full members)
        if not os.path.exists(self.subscriptions_file):
            with open(self.subscriptions_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['player_name', 'subscription_type', 'start_date', 'expiry_date', 
                               'amount', 'status', 'auto_renew'])
        
        # Shared Purchases file
        if not os.path.exists(self.purchases_file):
            with open(self.purchases_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['purchase_id', 'date', 'item_name', 'total_amount', 
                               'split_between', 'individual_share', 'description'])
    
    def get_player_name_without_pair(self, player_str):
        """Extract player name without pair number"""
        if not player_str:
            return ""
        
        player_str = str(player_str).strip()
        
        if '-' in player_str:
            parts = player_str.rsplit('-', 1)
            if len(parts) == 2:
                if parts[1].strip().isdigit():
                    return parts[0].strip()
        
        return player_str
    
    def get_all_players(self):
        """Get all players from Players.csv"""
        players = []
        
        if not os.path.exists(self.players_file):
            logging.warning(f"Players file not found: {self.players_file}")
            return players
        
        try:
            with open(self.players_file, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                for row in reader:
                    if row and row[0].strip():
                        player_data = row[0].strip()
                        player_type = row[1].strip() if len(row) > 1 and row[1].strip() else 'full'
                        
                        player_name = self.get_player_name_without_pair(player_data)
                        
                        players.append({
                            'name_with_pair': player_data,
                            'name': player_name,
                            'type': player_type
                        })
        except Exception as e:
            logging.error(f"Error reading players file: {e}")
        
        return players
    
    def add_transaction(self, player_name, trans_type, category, amount, description, 
                       session_date=None, status='pending', transaction_date=None):
        """
        Add a transaction for a player
        trans_type: 'charge' or 'payment'
        category: 'session_fee', 'subscription', 'purchase', 'custom', 'payment', 'refund'
        transaction_date: Optional custom date for the transaction (format: 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM:SS')
        """
        try:
            transaction_id = f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Use provided transaction date or current date
            if transaction_date:
                # Parse the provided date
                if len(transaction_date) == 10:  # Just date, add time
                    date = transaction_date + ' ' + datetime.now().strftime('%H:%M:%S')
                else:
                    date = transaction_date
            else:
                date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            with open(self.transactions_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    transaction_id,
                    player_name,
                    date,
                    trans_type,
                    category,
                    f"{amount:.2f}",
                    description,
                    session_date or date.split()[0],
                    status
                ])
            
            # Update player account balance
            self._update_player_balance(player_name)
            
            logging.info(f"Transaction added: {transaction_id} for {player_name}")
            return True, transaction_id
            
        except Exception as e:
            logging.error(f"Error adding transaction: {e}")
            return False, str(e)
    
    def add_payment(self, player_name, amount, payment_method='cash', notes='', payment_date=None):
        """Record a payment from a player"""
        description = f"Payment received via {payment_method}"
        if notes:
            description += f" - {notes}"
        
        return self.add_transaction(
            player_name=player_name,
            trans_type='payment',
            category='payment',
            amount=amount,
            description=description,
            status='completed',
            transaction_date=payment_date
        )
    
    def add_session_charges(self, session_date, charges_dict):
        """
        Add session charges for multiple players
        charges_dict: {player_name: amount}
        """
        results = []
        for player_name, amount in charges_dict.items():
            success, result = self.add_transaction(
                player_name=player_name,
                trans_type='charge',
                category='session_fee',
                amount=amount,
                description=f"Session fee for {session_date}",
                session_date=session_date,
                status='pending'
            )
            results.append((player_name, success, result))
        
        return results
    
    def add_shared_purchase(self, item_name, total_amount, players_list, description='', purchase_date=None):
        """
        Record a shared purchase split among players
        players_list: list of player names
        purchase_date: Optional date for the purchase (format: 'YYYY-MM-DD')
        """
        try:
            purchase_id = f"PUR-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Use provided purchase date or current date
            if purchase_date:
                date = purchase_date
            else:
                date = datetime.now().strftime('%Y-%m-%d')
            
            individual_share = total_amount / len(players_list) if players_list else 0
            
            # Record the purchase
            with open(self.purchases_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    purchase_id,
                    date,
                    item_name,
                    f"{total_amount:.2f}",
                    ','.join(players_list),
                    f"{individual_share:.2f}",
                    description
                ])
            
            # Add transactions for each player
            for player_name in players_list:
                self.add_transaction(
                    player_name=player_name,
                    trans_type='charge',
                    category='purchase',
                    amount=individual_share,
                    description=f"Share of {item_name} ({len(players_list)} way split)",
                    status='pending',
                    transaction_date=date
                )
            
            logging.info(f"Shared purchase recorded: {purchase_id}")
            return True, purchase_id
            
        except Exception as e:
            logging.error(f"Error recording shared purchase: {e}")
            return False, str(e)
    
    def add_subscription(self, player_name, subscription_type, duration_months, amount, auto_renew=False, start_date=None):
        """
        Add or renew a subscription for a full member
        subscription_type: 'monthly', 'quarterly', 'annual'
        start_date: Optional custom start date (format: 'YYYY-MM-DD')
        """
        try:
            # Use provided start date or current date
            if start_date:
                start_date_obj = datetime.strptime(start_date, '%Y-%m-%d')
            else:
                start_date_obj = datetime.now()
            
            expiry_date = start_date_obj + timedelta(days=duration_months * 30)
            
            # Check if player already has an active subscription
            existing = self.get_player_subscription(player_name)
            if existing and existing['status'] == 'active':
                # Extend from current expiry
                current_expiry = datetime.strptime(existing['expiry_date'], '%Y-%m-%d')
                if current_expiry > start_date_obj:
                    expiry_date = current_expiry + timedelta(days=duration_months * 30)
            
            with open(self.subscriptions_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    player_name,
                    subscription_type,
                    start_date_obj.strftime('%Y-%m-%d'),
                    expiry_date.strftime('%Y-%m-%d'),
                    f"{amount:.2f}",
                    'active',
                    'yes' if auto_renew else 'no'
                ])
            
            # Add transaction for subscription payment (use start date for transaction)
            self.add_transaction(
                player_name=player_name,
                trans_type='charge',
                category='subscription',
                amount=amount,
                description=f"{subscription_type.capitalize()} subscription ({duration_months} months)",
                status='pending',
                transaction_date=start_date_obj.strftime('%Y-%m-%d')
            )
            
            logging.info(f"Subscription added for {player_name}: {subscription_type}")
            return True, expiry_date.strftime('%Y-%m-%d')
            
        except Exception as e:
            logging.error(f"Error adding subscription: {e}")
            return False, str(e)
    
    def get_player_subscription(self, player_name):
        """Get current subscription details for a player"""
        try:
            with open(self.subscriptions_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                subscriptions = [row for row in reader if row['player_name'] == player_name]
                
                if subscriptions:
                    # Return most recent subscription
                    latest = max(subscriptions, key=lambda x: x['expiry_date'])
                    
                    # Check if expired
                    expiry_date = datetime.strptime(latest['expiry_date'], '%Y-%m-%d')
                    if expiry_date < datetime.now():
                        latest['status'] = 'expired'
                    
                    return latest
                
                return None
                
        except Exception as e:
            logging.error(f"Error getting subscription: {e}")
            return None
    
    def get_player_transactions(self, player_name, start_date=None, end_date=None, 
                                trans_type=None, category=None):
        """
        Get transactions for a player with optional filters
        """
        try:
            transactions = []
            
            with open(self.transactions_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row['player_name'] != player_name:
                        continue
                    
                    # Apply filters
                    if start_date:
                        trans_date = datetime.strptime(row['date'].split()[0], '%Y-%m-%d')
                        filter_start = datetime.strptime(start_date, '%Y-%m-%d')
                        if trans_date < filter_start:
                            continue
                    
                    if end_date:
                        trans_date = datetime.strptime(row['date'].split()[0], '%Y-%m-%d')
                        filter_end = datetime.strptime(end_date, '%Y-%m-%d')
                        if trans_date > filter_end:
                            continue
                    
                    if trans_type and row['type'] != trans_type:
                        continue
                    
                    if category and row['category'] != category:
                        continue
                    
                    transactions.append(row)
            
            # Sort by date (newest first)
            transactions.sort(key=lambda x: x['date'], reverse=True)
            
            return transactions
            
        except Exception as e:
            logging.error(f"Error getting transactions: {e}")
            return []
    
    def _update_player_balance(self, player_name):
        """Update player's account balance"""
        try:
            transactions = self.get_player_transactions(player_name)
            
            total_charges = sum(float(t['amount']) for t in transactions if t['type'] == 'charge')
            total_payments = sum(float(t['amount']) for t in transactions if t['type'] == 'payment')
            outstanding_balance = total_charges - total_payments
            
            # Update or create account record
            accounts = {}
            if os.path.exists(self.accounts_file):
                with open(self.accounts_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        accounts[row['player_name']] = row
            
            accounts[player_name] = {
                'player_name': player_name,
                'total_charges': f"{total_charges:.2f}",
                'total_payments': f"{total_payments:.2f}",
                'outstanding_balance': f"{outstanding_balance:.2f}",
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'notes': accounts.get(player_name, {}).get('notes', '')
            }
            
            # Write back to file
            with open(self.accounts_file, 'w', newline='', encoding='utf-8') as f:
                fieldnames = ['player_name', 'total_charges', 'total_payments', 
                            'outstanding_balance', 'last_updated', 'notes']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for account in accounts.values():
                    writer.writerow(account)
            
            logging.debug(f"Updated balance for {player_name}: ${outstanding_balance:.2f}")
            
        except Exception as e:
            logging.error(f"Error updating player balance: {e}")
    
    def get_player_account_summary(self, player_name):
        """Get complete account summary for a player"""
        try:
            # Get account balance
            account = None
            if os.path.exists(self.accounts_file):
                with open(self.accounts_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row['player_name'] == player_name:
                            account = row
                            break
            
            if not account:
                account = {
                    'player_name': player_name,
                    'total_charges': '0.00',
                    'total_payments': '0.00',
                    'outstanding_balance': '0.00',
                    'last_updated': 'Never',
                    'notes': ''
                }
            
            # Get subscription details
            subscription = self.get_player_subscription(player_name)
            
            # Get recent transactions
            transactions = self.get_player_transactions(player_name)[:10]  # Last 10
            
            # Get shared purchases
            shared_purchases = []
            if os.path.exists(self.purchases_file):
                with open(self.purchases_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if player_name in row['split_between'].split(','):
                            shared_purchases.append(row)
            
            summary = {
                'account': account,
                'subscription': subscription,
                'recent_transactions': transactions,
                'shared_purchases': shared_purchases[-5:]  # Last 5
            }
            
            return summary
            
        except Exception as e:
            logging.error(f"Error getting account summary: {e}")
            return None
    
    def get_all_accounts(self):
        """Get all player accounts"""
        accounts = []
        
        try:
            if os.path.exists(self.accounts_file):
                with open(self.accounts_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    accounts = list(reader)
            
            # Sort by outstanding balance (highest first)
            accounts.sort(key=lambda x: float(x['outstanding_balance']), reverse=True)
            
        except Exception as e:
            logging.error(f"Error getting all accounts: {e}")
        
        return accounts
    
    def mark_transaction_paid(self, transaction_id):
        """Mark a transaction as completed/paid"""
        try:
            transactions = []
            updated = False
            
            with open(self.transactions_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                transactions = list(reader)
            
            for trans in transactions:
                if trans['transaction_id'] == transaction_id:
                    trans['status'] = 'completed'
                    updated = True
                    break
            
            if updated:
                with open(self.transactions_file, 'w', newline='', encoding='utf-8') as f:
                    fieldnames = ['transaction_id', 'player_name', 'date', 'type', 'category', 
                                'amount', 'description', 'session_date', 'status']
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(transactions)
                
                logging.info(f"Transaction {transaction_id} marked as paid")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"Error marking transaction paid: {e}")
            return False
    
    def generate_statement_text(self, player_name, include_paid=False):
        """Generate a text statement for email"""
        summary = self.get_player_account_summary(player_name)
        
        if not summary:
            return "Error generating statement"
        
        account = summary['account']
        subscription = summary['subscription']
        
        statement = f"""
ACCOUNT STATEMENT
BadminCAB - Badminton Court Allocation
=====================================

Player Name: {player_name}
Statement Date: {datetime.now().strftime('%d %B %Y')}

ACCOUNT SUMMARY
---------------
Total Charges:      ${account['total_charges']}
Total Payments:     ${account['total_payments']}
Outstanding Balance: ${account['outstanding_balance']}
Last Updated:       {account['last_updated']}

"""
        
        if subscription:
            statement += f"""
SUBSCRIPTION DETAILS
--------------------
Type:        {subscription['subscription_type'].capitalize()}
Status:      {subscription['status'].upper()}
Start Date:  {subscription['start_date']}
Expiry Date: {subscription['expiry_date']}
Amount:      ${subscription['amount']}
Auto-Renew:  {subscription['auto_renew'].upper()}

"""
        
        # Recent transactions
        transactions = summary['recent_transactions']
        if not include_paid:
            transactions = [t for t in transactions if t['status'] != 'completed']
        
        if transactions:
            statement += """
RECENT TRANSACTIONS
-------------------
Date                Type       Category      Amount    Status      Description
"""
            for trans in transactions:
                statement += f"{trans['date']:20s} {trans['type']:10s} {trans['category']:13s} ${float(trans['amount']):8.2f} {trans['status']:11s} {trans['description']}\n"
        
        statement += """

=====================================
For queries, please contact BadmiPorul
Thank you for being part of BadminCAB!
"""
        
        return statement
    
    def export_statement_csv(self, player_name, filename):
        """Export player statement to CSV file"""
        try:
            transactions = self.get_player_transactions(player_name)
            
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                fieldnames = ['date', 'type', 'category', 'amount', 'description', 'status']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for trans in transactions:
                    writer.writerow({
                        'date': trans['date'],
                        'type': trans['type'],
                        'category': trans['category'],
                        'amount': trans['amount'],
                        'description': trans['description'],
                        'status': trans['status']
                    })
            
            return True
            
        except Exception as e:
            logging.error(f"Error exporting statement: {e}")
            return False