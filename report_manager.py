####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added accounts management system, Email sending, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

import csv
import os
import sys
from datetime import datetime
from collections import defaultdict
import logging

class ReportManager:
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
        
        # Data files in _internal folder (frozen) or base path (dev)
        self.match_history_file = os.path.join(self.internal_path, 'match_history_log.csv')
        self.report_settings_file = os.path.join(self.internal_path, 'report_settings.csv')
        
        logging.debug(f"ReportManager paths - Frozen: {getattr(sys, 'frozen', False)}")
        logging.debug(f"Base path: {self.base_path}")
        logging.debug(f"_internal path: {self.internal_path}")
        logging.debug(f"Players file: {self.players_file}")
        logging.debug(f"Match history: {self.match_history_file}")
        logging.debug(f"Report settings: {self.report_settings_file}")
              
        # Default settings
        self.default_settings = {
            'casual_charge_per_session': 10.0,
            'default_court_hire': 0.0,
            'shuttle_cost': 3.0,
            'casual_charge_type': 'fixed'  # 'fixed' or 'split'
        }
        
        # Ensure report settings file exists
        self._initialize_report_settings()
    
    def _initialize_report_settings(self):
        """Create report settings file if it doesn't exist"""
        if not os.path.exists(self.report_settings_file):
            os.makedirs(os.path.dirname(self.report_settings_file), exist_ok=True)
            with open(self.report_settings_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['setting', 'value'])
                writer.writerow(['casual_charge_per_session', '10.0'])
                writer.writerow(['default_court_hire', '0.0'])
                writer.writerow(['shuttle_cost', '3.0'])
    
    def get_report_settings(self):
        """Get report settings"""
        settings = dict(self.default_settings)
        
        if os.path.exists(self.report_settings_file):
            try:
                with open(self.report_settings_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        key = row.get('setting', '').strip()
                        value = row.get('value', '').strip()
                        if key and value:
                            # Handle numeric or string settings correctly
                            if key in ['casual_charge_per_session', 'default_court_hire', 'shuttle_cost']:
                                try:
                                    settings[key] = float(value)
                                except ValueError:
                                    settings[key] = 0.0
                            else:
                                settings[key] = value  # keep string as-is
            except Exception as e:
                logging.error(f"Error reading report settings: {e}")
        
        return settings

    
    def save_report_settings(self, settings):
        """Save report settings"""
        try:
            os.makedirs(os.path.dirname(self.report_settings_file), exist_ok=True)
            with open(self.report_settings_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['setting', 'value'])
                # Save all settings, handling both numeric and string values
                writer.writerow(['casual_charge_per_session', str(settings.get('casual_charge_per_session', 10.0))])
                writer.writerow(['default_court_hire', str(settings.get('default_court_hire', 0.0))])
                writer.writerow(['shuttle_cost', str(settings.get('shuttle_cost', 3.0))])
                writer.writerow(['casual_charge_type', str(settings.get('casual_charge_type', 'fixed'))])
            
            logging.info(f"Saved report settings: {settings}")
            return True
        except Exception as e:
            logging.error(f"Error saving report settings: {e}")
            return False
    
    def parse_player_name(self, player_str):
        """Extract player name without pair number"""
        if not player_str:
            return ""
        
        player_str = str(player_str).strip()
        
        if '-' in player_str:
            # Split by last hyphen
            parts = player_str.rsplit('-', 1)
            if len(parts) == 2:
                # Check if last part is a digit (pair number)
                if parts[1].strip().isdigit():
                    return parts[0].strip()
        
        return player_str
    
    def get_players_with_types(self):
        """Get all players with their types (full/casual)"""
        players = []
        
        if not os.path.exists(self.players_file):
            logging.warning(f"Players file not found: {self.players_file}")
            return players
        
        try:
            with open(self.players_file, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                for row in reader:
                    if row and row[0].strip():
                        # Format: PlayerName-PairNum,PlayerType or PlayerName,PlayerType
                        player_data = row[0].strip()
                        player_type = row[1].strip() if len(row) > 1 and row[1].strip() else 'full'
                        
                        # Validate player type
                        if player_type not in ['full', 'casual']:
                            player_type = 'full'
                        
                        player_name = self.parse_player_name(player_data)
                        
                        players.append({
                            'name_with_pair': player_data,
                            'name': player_name,
                            'type': player_type
                        })
                        
                        logging.debug(f"Loaded player: {player_name} ({player_data}) - Type: {player_type}")
        except Exception as e:
            logging.error(f"Error reading players file: {e}")
        
        return players
    
    def save_player_types(self, player_types):
        """Save player types back to Players.csv"""
        try:
            with open(self.players_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                for name_with_pair, player_type in player_types.items():
                    writer.writerow([name_with_pair, player_type])
            
            logging.info(f"Saved {len(player_types)} player types")
            return True
        except Exception as e:
            logging.error(f"Error saving player types: {e}")
            return False
    
    def get_match_history(self, date_filter=None):
        """Get match history, optionally filtered by date"""
        matches = []
        
        if not os.path.exists(self.match_history_file):
            logging.warning(f"Match history file not found: {self.match_history_file}")
            return matches
        
        try:
            with open(self.match_history_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    timestamp_str = row.get('Timestamp', '').strip()
                    if not timestamp_str:
                        continue
                    
                    try:
                        timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                        match_date = timestamp.date()
                        
                        # Filter by date if specified
                        if date_filter:
                            try:
                                filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
                                if match_date != filter_date:
                                    continue
                            except ValueError:
                                logging.error(f"Invalid date filter: {date_filter}")
                                continue
                        
                        matches.append({
                            'round': row.get('Round', '').strip(),
                            'timestamp': timestamp_str,
                            'date': match_date.strftime('%Y-%m-%d'),
                            'location': row.get('Location', '').strip(),
                            'players': row.get('Players', '').strip(),
                            'duration': row.get('Duration (min)', '').strip(),
                            'status': row.get('Status', '').strip(),
                            'assignment_type': row.get('Assignment Type', '').strip(),
                            'play_mode': row.get('Play Mode', 'Doubles').strip()
                        })
                    except ValueError as e:
                        logging.warning(f"Error parsing match row: {e}")
                        continue
            
            logging.info(f"Loaded {len(matches)} matches for date: {date_filter}")
        except Exception as e:
            logging.error(f"Error reading match history: {e}")
        
        return matches
    
    def calculate_player_costs(self, date_filter, court_hire_charge=None, shuttle_count=0, other_expenses=0.0):
        """Calculate costs for each player for a specific date"""
        settings = self.get_report_settings()
        logging.info(f"[ReportManager] Loaded settings: {settings}")

        if court_hire_charge is None:
            court_hire_charge = settings.get('default_court_hire', 0.0)

        shuttle_cost = settings.get('shuttle_cost', 3.0)

        # Calculate total shuttle cost
        total_shuttle_cost = shuttle_count * shuttle_cost

        logging.info(f"[ReportManager] Date: {date_filter} - shuttle_count={shuttle_count}, shuttle_cost={shuttle_cost}, total_shuttle_cost={total_shuttle_cost:.2f}, other_expenses={other_expenses:.2f}")

        # Get players with types
        players_dict = {}
        for player in self.get_players_with_types():
            players_dict[player['name']] = player['type']
        logging.debug(f"[ReportManager] Player types loaded: {players_dict}")

        # Get matches for the date
        matches = self.get_match_history(date_filter)

        # If no matches, return empty result
        if not matches:
            logging.info(f"[ReportManager] No matches for date {date_filter}. Returning empty costs.")
            return {
                'players': [],
                'total_court_hire': court_hire_charge,
                'total_shuttles': shuttle_count,
                'shuttle_cost_per_unit': shuttle_cost,
                'total_shuttle_cost': 0.0,
                'other_expenses': other_expenses,
                'total_base_cost': court_hire_charge + other_expenses,
                'total_casual_charges': 0.0,
                'remaining_for_full_members': 0.0,
                'full_member_count': 0,
                'casual_member_count': 0,
                'total_collected': 0.0
            }

        # Track player sessions
        player_sessions = defaultdict(lambda: {'sessions': 0, 'type': 'full'})

        for match in matches:
            if match['status'] == 'Playing':
                players_str = match['players']
                play_mode = match.get('play_mode', 'Doubles')

                logging.debug(f"[ReportManager] Processing match: {players_str} (Mode: {play_mode})")

                # Parse players from the match
                players = []
                if play_mode == 'Teams':
                    for part in players_str.split(' vs '):
                        for p in part.split(','):
                            if p.strip():
                                players.append(p.strip())
                else:
                    players = [p.strip() for p in players_str.split(',') if p.strip()]

                # Count sessions for each player
                for player_name_raw in players:
                    player_name = self.parse_player_name(player_name_raw)
                    if player_name:
                        player_type = players_dict.get(player_name, 'full')
                        player_sessions[player_name]['sessions'] += 1
                        player_sessions[player_name]['type'] = player_type

                        logging.debug(f"  [ReportManager] Player: {player_name} - Type: {player_type} - Sessions: {player_sessions[player_name]['sessions']}")

        logging.info(f"[ReportManager] Total players tracked: {len(player_sessions)}")

        # Separate full and casual members (now that sessions are known)
        full_members = [p for p, data in player_sessions.items() if data['type'] == 'full']
        casual_members = [p for p, data in player_sessions.items() if data['type'] == 'casual']

        logging.debug(f"[ReportManager] Full members: {len(full_members)}, Casual members: {len(casual_members)}")

        # Decide casual charge type AFTER members are known
        cas_charge_type = settings.get('casual_charge_type', 'fixed')
        logging.info(f"[ReportManager] Using casual_charge_type: {cas_charge_type}")

        if cas_charge_type == 'split':
            total_players_count = len(casual_members) + len(full_members)
            if total_players_count <= 0:
                logging.warning("[ReportManager] No players to split charges among; setting casual_charge = 0.0")
                casual_charge = 0.0
            else:
                casual_charge = (court_hire_charge + total_shuttle_cost + other_expenses) / total_players_count
                logging.info(f"[ReportManager] Calculated split casual_charge: {casual_charge:.3f} (base {court_hire_charge} + shuttle {total_shuttle_cost:.3f} + other {other_expenses:.3f} / {total_players_count})")
        else:
            casual_charge = settings.get('casual_charge_per_session', 10.0)
            logging.info(f"[ReportManager] Using fixed casual_charge_per_session: {casual_charge:.3f}")

        # Calculate total casual charges - flat rate per casual player (or split-derived)
        total_casual_charges = len(casual_members) * casual_charge

        # Total base cost = court hire + shuttle cost + other expenses
        total_base_cost = court_hire_charge + total_shuttle_cost + other_expenses

        # Remaining charge for full members after casual charges
        remaining_charge = max(0, total_base_cost - total_casual_charges)

        # Split remaining charge among full members
        full_member_count = len(full_members)
        charge_per_full_member = remaining_charge / full_member_count if full_member_count > 0 else 0

        # Build result
        player_costs = []

        # Calculate total number of players for shuttle share
        total_players = len(casual_members) + len(full_members)

        for player_name, data in player_sessions.items():
            if data['type'] == 'casual':
                cost = casual_charge
            else:
                cost = charge_per_full_member

            shuttle_share = total_shuttle_cost / total_players if total_players > 0 else 0

            player_costs.append({
                'name': player_name,
                'type': data['type'],
                'sessions': data['sessions'],
                'cost': round(cost, 3),
                'shuttle_share': round(shuttle_share, 3)
            })

        # Sort by name
        player_costs.sort(key=lambda x: x['name'])

        total_collected = sum(p['cost'] for p in player_costs)

        result = {
            'players': player_costs,
            'total_court_hire': court_hire_charge,
            'total_shuttles': shuttle_count,
            'shuttle_cost_per_unit': shuttle_cost,
            'total_shuttle_cost': round(total_shuttle_cost, 3),
            'other_expenses': other_expenses,
            'total_base_cost': round(total_base_cost, 3),
            'total_casual_charges': round(total_casual_charges, 3),
            'remaining_for_full_members': round(remaining_charge, 3),
            'full_member_count': full_member_count,
            'casual_member_count': len(casual_members),
            'total_collected': round(total_collected, 3)
        }

        logging.info(f"[ReportManager] Cost calculation complete: total_collected={result['total_collected']}, total_casual_charges={result['total_casual_charges']}")
        return result

    
    def get_date_summary(self, date_filter):
        """Get summary statistics for a date"""
        matches = self.get_match_history(date_filter)
        
        # Get unique rounds
        unique_rounds = set()
        for m in matches:
            if m['round']:
                unique_rounds.add(m['round'])
        
        total_rounds = len(unique_rounds)
        total_matches = len([m for m in matches if m['status'] == 'Playing'])
        
        # Get unique players
        unique_players = set()
        for match in matches:
            if match['status'] == 'Playing':
                players_str = match['players']
                play_mode = match.get('play_mode', 'Doubles')
                
                players = []
                if play_mode == 'Teams':
                    for part in players_str.split(' vs '):
                        players.extend([p.strip() for p in part.split(',') if p.strip()])
                else:
                    players = [p.strip() for p in players_str.split(',') if p.strip()]
                
                for player_name_raw in players:
                    player_name = self.parse_player_name(player_name_raw)
                    if player_name:
                        unique_players.add(player_name)
        
        summary = {
            'total_rounds': total_rounds,
            'total_matches': total_matches,
            'total_players': len(unique_players)
        }
        
        logging.info(f"Date summary for {date_filter}: {summary}")
        
        return summary