####################################################################################################################################
#   Version Date            Prod.Own    Code    Description
####################################################################################################################################
#   26      21-Dec-2025     S.K.Sami    Claude  Added comprehensive accounts management system, updated Py3.13 Pyinstaller6.17
####################################################################################################################################

import sys
import os

# Note: DLL loading is handled by pyi_rth_badmincab.py runtime hook

from flask import Flask, render_template, request, jsonify, session, send_from_directory, redirect, url_for
import random
import csv
from datetime import datetime
import webbrowser
import threading
import logging
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Import the external program classes
from license_manager import LicenseManager
from report_manager import ReportManager
from accounts_manager import AccountsManager
from accounts_import_export import AccountsImportExport
from email_service import email_service
import email_config

# Set up logging to console
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

def get_base_path():
    """Get base path for resources (handles both dev and frozen)"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.abspath(".")

def get_internal_path():
    """Get _internal folder path (PyInstaller 6.x) or bin path (fallback)"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 6.x uses _internal folder
        exe_dir = os.path.dirname(sys.executable)
        internal_path = os.path.join(exe_dir, '_internal')
        
        # Fallback to bin for older builds
        if not os.path.exists(internal_path):
            internal_path = os.path.join(exe_dir, 'bin')
        
        return internal_path
    else:
        return os.path.abspath(".")



# Set up paths for Flask
base_path = get_base_path()
internal_path = get_internal_path()

logging.debug(f"Base path: {base_path}")
logging.debug(f"Internal path: {internal_path}")
logging.debug(f"Frozen: {getattr(sys, 'frozen', False)}")

if getattr(sys, 'frozen', False):
    template_folder = os.path.join(internal_path, 'templates')
    static_folder = os.path.join(internal_path, 'static')
else:
    template_folder = os.path.join(base_path, 'templates')
    static_folder = os.path.join(base_path, 'static')

logging.debug(f"Template folder: {template_folder}")
logging.debug(f"Static folder: {static_folder}")
logging.debug(f"Templates exist: {os.path.exists(template_folder)}")
logging.debug(f"Static exists: {os.path.exists(static_folder)}")

# import AccountsManager
accounts_manager = AccountsManager(internal_path)  # Changed from base_path
# import accounts_import_export
accounts_import_export = AccountsImportExport(accounts_manager)

# Create Flask app with explicit paths
app = Flask(__name__, 
            template_folder=template_folder,
            static_folder=static_folder)
app.secret_key = 'supersecretkey'

browser_opened = False
license_manager = LicenseManager()

# Initialize report manager with base_path (not bin_path)
report_manager = ReportManager(internal_path if getattr(sys, 'frozen', False) else base_path)

# Function to check the license availability
def check_license_middleware():
    """Middleware to check license before allowing access"""
    if request.endpoint in ['license_page', 'request_trial', 'activate_license', 'license_status', 'static']:
        return None
    
    if request.path.startswith('/static/'):
        return None
    
    license_status = license_manager.validate_license()
    
    if not license_status['valid']:
        return redirect(url_for('license_page'))
    
    if license_status.get('remaining_days', 0) <= 7:
        session['license_warning'] = f"License expires in {license_status['remaining_days']} days"
    
    return None

@app.before_request
def before_request():
    result = check_license_middleware()
    if result:
        return result

@app.route('/license')
def license_page():
    """License activation/status page"""
    license_status = license_manager.get_license_status()
    return render_template('license.html', 
                         machine_id=license_status['machine_id'],
                         license_info=license_status['license_info'])

@app.route('/request_trial', methods=['POST'])
def request_trial():
    """Request trial license"""
    result = license_manager.request_trial_license()
    return jsonify(result)

@app.route('/activate_license', methods=['POST'])
def activate_license():
    """Activate license with key"""
    data = request.json
    license_key = data.get('license_key')
    
    if not license_key:
        return jsonify({'success': False, 'error': 'License key required'})
    
    result = license_manager.activate_license(license_key)
    return jsonify(result)

@app.route('/license_status')
def license_status():
    """Get current license status"""
    status = license_manager.get_license_status()
    return jsonify(status)

def open_browser():
    global browser_opened
    if not browser_opened:
        browser_opened = True
        webbrowser.open("http://127.0.0.1:5000")

def get_resource_path(filename, subfolder='static'):
    """Get full path to resource file"""
    if getattr(sys, 'frozen', False):
        return os.path.join(internal_path, subfolder, filename)
    else:
        return os.path.join(base_path, subfolder, filename)

def get_data_file_path(filename):
    """Get path for data files (logs, selections)
    These go in _internal folder for frozen builds, base path for dev"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 6.x: data files in _internal
        return os.path.join(internal_path, filename)
    else:
        return os.path.join(base_path, filename)

def parse_player_with_pair(player_str):
    """Parse player string to extract name and pair number if present.
    Format: 'PlayerName' or 'PlayerName-pair_number'
    Returns: (player_name, pair_number or None)
    """
    player_str = str(player_str).strip()
    
    # Check if there's a hyphen followed by a number at the end
    if '-' in player_str:
        # Split by last hyphen to handle names with hyphens
        last_hyphen_idx = player_str.rfind('-')
        potential_name = player_str[:last_hyphen_idx].strip()
        pair_str = player_str[last_hyphen_idx+1:].strip()
        
        # Try to parse pair number
        try:
            pair_number = int(pair_str)
            return potential_name, pair_number
        except ValueError:
            # Not a valid number, treat whole thing as player name
            return player_str, None
    
    return player_str, None

def get_player_pairs_and_singles(players_with_pairs):
    """Organize players into pairs and singles."""
    pairs = {}
    singles = []
    
    for player_name, pair_number in players_with_pairs:
        if pair_number is not None:
            if pair_number not in pairs:
                pairs[pair_number] = []
            pairs[pair_number].append(player_name)
            logging.debug(f"[PAIR] {player_name} -> Pair {pair_number}")
        else:
            singles.append(player_name)
            logging.debug(f"[SINGLE] {player_name}")
    
    # Validate pairs (each pair should have exactly 2 players)
    valid_pairs = {}
    for pair_num, players in pairs.items():
        if len(players) == 2:
            valid_pairs[pair_num] = sorted(players)
            logging.debug(f"[VALID PAIR {pair_num}] {players}")
        else:
            # If a pair doesn't have exactly 2 players, treat as singles
            logging.warning(f"[INVALID PAIR {pair_num}] Only {len(players)} player(s): {players}")
            singles.extend(players)
    
    logging.debug(f"[ASSIGNMENT] Valid pairs: {len(valid_pairs)}, Singles: {len(singles)}")
    return valid_pairs, singles

def log_match_history(round_num, court_assignments, resting_players, match_minutes, court_labels, shuttle_count, is_manual=False, play_mode='Doubles'):
    if not license_manager.check_feature_permission('basic_allocation'):
        logging.warning("Feature not available in current license")
        return
    
    log_file = get_data_file_path('match_history_log.csv')
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows = []

    for i, court in enumerate(court_assignments):
        court_name = court_labels[i] if i < len(court_labels) else f'Court {i+1}'
        assignment_type = 'Manual' if is_manual else 'Auto'
        
        if play_mode == 'Teams':
            court_display = ' vs '.join([', '.join(team) for team in court])
        else:
            court_display = ', '.join(court)
            
        rows.append([
            round_num, timestamp, court_name, court_display,
            match_minutes, 'Playing', shuttle_count, assignment_type, play_mode
        ])
    
    if resting_players:
        assignment_type = 'Manual' if is_manual else 'Auto'
        
        if play_mode == 'Teams':
            resting_display = ' | '.join([', '.join(team) for team in resting_players])
        else:
            resting_display = ', '.join(resting_players)
            
        rows.append([
            round_num, timestamp, 'Resting', resting_display,
            match_minutes, 'Resting', shuttle_count, assignment_type, play_mode
        ])

    file_exists = os.path.isfile(log_file)
    max_retries = 5
    delay_seconds = 2

    for attempt in range(max_retries):
        try:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            with open(log_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(['Round', 'Timestamp', 'Location', 'Players', 'Duration (min)', 'Status', 'Shuttle Used', 'Assignment Type', 'Play Mode'])
                writer.writerows(rows)
            break
        except PermissionError:
            logging.debug(f"[WARNING] Could not write to {log_file} (attempt {attempt + 1}/{max_retries})")
            time.sleep(delay_seconds)
    else:
        logging.debug(f"[ERROR] Failed to write to {log_file} after {max_retries} attempts.")

rest_history = {}
team_rest_history = {}
round_counter = 1
last_logged_round = 0

def assign_courts(players, num_courts):
    """Assign players to courts with pair support and fair rotation for all."""
    license_info = license_manager.validate_license()
    if license_info['valid']:
        max_players = license_info.get('max_players', 50)
        max_courts = license_info.get('max_courts', 10)
        
        if len(players) > max_players:
            raise ValueError(f"License allows maximum {max_players} players")
        if num_courts > max_courts:
            raise ValueError(f"License allows maximum {max_courts} courts")
    
    # Parse players and extract pairs
    players_with_pairs = [parse_player_with_pair(p) for p in players]
    paired_groups, single_players = get_player_pairs_and_singles(players_with_pairs)
    
    # Create list of units: each unit is either a pair (2 names) or a single (1 name)
    units = []
    for pair in sorted(paired_groups.values()):
        units.append(pair)
    for single in sorted(single_players):
        units.append([single])
    
    total_playing_slots = num_courts * 4
    total_units = len(units)
    
    # Calculate how many players will rest
    total_players = sum(len(u) for u in units)
    num_resting_players = max(0, total_players - total_playing_slots)
    
    if 'rest_rotation_index' not in session:
        session['rest_rotation_index'] = 0
    
    rest_rotation_index = session['rest_rotation_index']
    
    # -------------------------------
    # 1. Determine resting units fairly
    # -------------------------------
    resting_units = []
    resting_player_count = 0
    
    for i in range(total_units):
        unit_idx = (rest_rotation_index + i) % total_units
        unit = units[unit_idx]
        unit_size = len(unit)
        
        if resting_player_count + unit_size <= num_resting_players:
            resting_units.append(unit)
            resting_player_count += unit_size
    
    # Units that will play
    playing_units = [u for u in units if u not in resting_units]
    
    # Flatten resting units into list of players
    all_resting = []
    for unit in resting_units:
        all_resting.extend(unit)
    
    # Randomize the units that will play
    random.shuffle(playing_units)
    
    # -------------------------------
    # 2. Assign playing units to courts (fixed version)
    # -------------------------------
    court_assignments = [[] for _ in range(num_courts)]
    unit_idx = 0
    
    for court_idx in range(num_courts):
        while len(court_assignments[court_idx]) < 4 and unit_idx < len(playing_units):
            unit = playing_units[unit_idx]
            players_to_add = len(court_assignments[court_idx]) + len(unit)
            
            if players_to_add <= 4:
                # Unit fits → place it
                court_assignments[court_idx].extend(unit)
                unit_idx += 1
            else:
                # Unit does NOT fit → try on next court
                break

    # -------------------------------
    # 3. SAFETY CHECK — ensure no unit gets lost
    # -------------------------------
    remaining_units = playing_units[unit_idx:]

    if remaining_units:
        for unit in remaining_units:
            for court in court_assignments:
                if len(court) + len(unit) <= 4:
                    court.extend(unit)
                    break  # placed safely
    
    # -------------------------------
    # 4. Update rotation index
    # -------------------------------
    session['rest_rotation_index'] = (
        (rest_rotation_index + len(resting_units)) % total_units
        if total_units > 0 else 0
    )
    
    logging.debug(f"[ROTATION] Total units: {total_units}, Resting units: {len(resting_units)}, Next index: {session['rest_rotation_index']}")
    logging.debug(f"[RESTING UNITS] {resting_units}")
    logging.debug(f"[PLAYING UNITS] {len(playing_units)} units")

    return court_assignments, all_resting

def assign_team_courts(teams, num_courts):
    license_info = license_manager.validate_license()
    if license_info['valid']:
        max_courts = license_info.get('max_courts', 10)
        
        if num_courts > max_courts:
            raise ValueError(f"License allows maximum {max_courts} courts")
    
    total_playing_teams = min(num_courts * 2, len(teams))
    num_resting_teams = len(teams) - total_playing_teams

    if 'team_rest_index' not in session:
        session['team_rest_index'] = 0

    sorted_teams = sorted(teams, key=lambda x: ', '.join(x))
    rest_index = session['team_rest_index']

    resting_teams = []
    for i in range(num_resting_teams):
        team_idx = (rest_index + i) % len(sorted_teams)
        resting_teams.append(sorted_teams[team_idx])

    playing_teams = [team for team in sorted_teams if team not in resting_teams]
    random.shuffle(playing_teams)

    court_assignments = []
    for i in range(num_courts):
        court_teams = []
        if i * 2 < len(playing_teams):
            court_teams.append(playing_teams[i * 2])
        if i * 2 + 1 < len(playing_teams):
            court_teams.append(playing_teams[i * 2 + 1])
        court_assignments.append(court_teams)

    session['team_rest_index'] = (rest_index + num_resting_teams) % len(sorted_teams)

    return court_assignments, resting_teams

def fill_empty_team_courts(current_assignments, resting_teams):
    updated_assignments = [list(court) for court in current_assignments]
    available_teams = [list(team) for team in resting_teams]
    random.shuffle(available_teams)

    for court in updated_assignments:
        if len(court) == 0:
            for _ in range(2):
                if not available_teams:
                    break
                next_team = available_teams.pop(0)
                if next_team not in court:
                    court.append(next_team)
        elif len(court) == 1:
            while available_teams:
                next_team = available_teams.pop(0)
                if next_team not in court:
                    court.append(next_team)
                    break
                else:
                    available_teams.append(next_team)
                    if all(t in court for t in available_teams):
                        break

    updated_resting = available_teams
    return updated_assignments, updated_resting

@app.route('/')
def index():
    license_warning = session.pop('license_warning', None)
    license_info = license_manager.validate_license()
    
    return render_template('index.html', 
                         license_warning=license_warning,
                         license_info=license_info)

@app.route('/get_players')
def get_players():
    player_file = get_resource_path('Players.csv')
    players = []

    if os.path.exists(player_file):
        with open(player_file, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if row and row[0].strip():
                    players.append(row[0].strip())

    return jsonify({'players': players})

@app.route('/get_teams')
def get_teams():
    teams_file = get_resource_path('Teams.csv')
    teams = []

    if os.path.exists(teams_file):
        with open(teams_file, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                team_players = [player.strip() for player in row if player.strip()]
                if len(team_players) >= 2:
                    teams.append(team_players)

    return jsonify({'teams': teams})

@app.route('/get_players_raw')
def get_players_raw():
    player_file = get_resource_path('Players.csv')
    content = ""
    
    try:
        if os.path.exists(player_file):
            with open(player_file, 'r', encoding='utf-8') as f:
                content = f.read()
        else:
            content = ""
    except Exception as e:
        logging.error(f"Error reading Players.csv: {e}")
        return jsonify({'error': 'Failed to read Players.csv'}), 500
    
    return jsonify({'content': content})

@app.route('/get_teams_raw')
def get_teams_raw():
    teams_file = get_resource_path('Teams.csv')
    content = ""
    
    try:
        if os.path.exists(teams_file):
            with open(teams_file, 'r', encoding='utf-8') as f:
                content = f.read()
        else:
            content = ""
    except Exception as e:
        logging.error(f"Error reading Teams.csv: {e}")
        return jsonify({'error': 'Failed to read Teams.csv'}), 500
    
    return jsonify({'content': content})

@app.route('/save_players', methods=['POST'])
def save_players():
    data = request.json
    content = data.get('content', '')
    
    player_file = get_resource_path('Players.csv')
    
    try:
        os.makedirs(os.path.dirname(player_file), exist_ok=True)
        
        with open(player_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logging.debug(f"[INFO] Players.csv updated successfully")
        return jsonify({'status': 'success', 'message': 'Players.csv saved successfully'})
        
    except Exception as e:
        logging.error(f"Error saving Players.csv: {e}")
        return jsonify({'error': 'Failed to save Players.csv'}), 500

@app.route('/save_teams', methods=['POST'])
def save_teams():
    data = request.json
    content = data.get('content', '')
    
    teams_file = get_resource_path('Teams.csv')
    
    try:
        os.makedirs(os.path.dirname(teams_file), exist_ok=True)
        
        with open(teams_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logging.debug(f"[INFO] Teams.csv updated successfully")
        return jsonify({'status': 'success', 'message': 'Teams.csv saved successfully'})
        
    except Exception as e:
        logging.error(f"Error saving Teams.csv: {e}")
        return jsonify({'error': 'Failed to save Teams.csv'}), 500

@app.route('/assign', methods=['POST'])
def reassign():
    global round_counter, last_logged_round

    try:
        data = request.json
        play_mode = data.get('play_mode', 'Doubles')
        court_numbers = data.get('court_numbers', [])
        if isinstance(court_numbers, str):
            court_numbers = [x.strip() for x in court_numbers.split(',') if x.strip()]
        num_courts = len(court_numbers)
        match_minutes = int(data.get('match_minutes', 15))
        shuttle_count = int(data.get('shuttle_count', 0))
        is_manual = data.get('is_manual', False)
        
        if play_mode == 'Teams':
            teams = data.get('teams', [])
            if is_manual and 'manual_assignments' in data:
                manual_data = data['manual_assignments']
                court_assignments, resting_players = fill_empty_team_courts(court_assignments, resting_players)
            else:
                court_assignments, resting_players = assign_team_courts(teams, num_courts)
        else:
            # Parse players and handle pair numbers BEFORE processing
            raw_players = data.get('players', [])
            # Normalize: split by comma if needed, but keep the pair info intact
            players = []
            for player in raw_players:
                if isinstance(player, str):
                    players.append(player.strip())
                else:
                    players.append(str(player).strip())
            
            if is_manual and 'manual_assignments' in data:
                manual_data = data['manual_assignments']
                court_assignments = manual_data.get('court_assignments', [])
                resting_players = manual_data.get('resting_players', [])
            else:
                court_assignments, resting_players = assign_courts(players, num_courts)

        if round_counter != last_logged_round:
            log_match_history(
                round_counter, court_assignments, resting_players,
                match_minutes, [f'Court {c}' for c in court_numbers],
                shuttle_count, is_manual, play_mode
            )
            last_logged_round = round_counter

        round_counter += 1

        if play_mode == 'Teams':
            logging.debug(f"[Info] Team Court allocation: {court_assignments}")
            logging.debug(f"[Info] Resting Teams: {resting_players}")
        else:
            logging.debug(f"[Info] Court allocation: {court_assignments}")
            logging.debug(f"[Info] Resting Players: {resting_players}")
        
        logging.debug(f"[Info] Assignment Type: {'Manual' if is_manual else 'Automatic'}")
        logging.debug(f"[Info] Play Mode: {play_mode}")

        return jsonify({
            'court_assignments': court_assignments,
            'resting_players': resting_players,
            'court_labels': [f'Court {num}' for num in court_numbers],
            'play_mode': play_mode
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

@app.route('/manual_assign', methods=['POST'])
def manual_assign():
    global round_counter, last_logged_round

    if not license_manager.check_feature_permission('manual_assignment'):
        return jsonify({'error': 'Manual assignment not available in current license'}), 403

    try:
        data = request.json
        court_assignments = data.get('court_assignments', [])
        resting_players = data.get('resting_players', [])
        court_numbers = data.get('court_numbers', [])
        match_minutes = int(data.get('match_minutes', 15))
        shuttle_count = int(data.get('shuttle_count', 0))
        play_mode = data.get('play_mode', 'Doubles')
        
        if isinstance(court_numbers, str):
            court_numbers = [x.strip() for x in court_numbers.split(',') if x.strip()]

        if play_mode == 'Teams':
            court_assignments, resting_players = fill_empty_team_courts(court_assignments, resting_players)

            for i, court in enumerate(court_assignments):
                if len(court) > 2:
                    return jsonify({'error': f'Court {i+1} has more than 2 teams'}), 400
        else:
            all_players = []
            for court in court_assignments:
                if isinstance(court[0], list):
                    for team in court:
                        all_players.extend(team)
                else:
                    all_players.extend(court)
            
            if isinstance(resting_players[0], list) if resting_players else False:
                for team in resting_players:
                    all_players.extend(team)
            else:
                all_players.extend(resting_players)
            
            if len(all_players) != len(set(all_players)):
                return jsonify({'error': 'Duplicate player assignments detected'}), 400

        if round_counter != last_logged_round:
            log_match_history(
                round_counter, court_assignments, resting_players,
                match_minutes, [f'Court {c}' for c in court_numbers],
                shuttle_count, is_manual=True, play_mode=play_mode
            )
            last_logged_round = round_counter

        round_counter += 1

        if play_mode == 'Teams':
            logging.debug(f"[Info] Manual Team Court allocation: {court_assignments}")
            logging.debug(f"[Info] Manual Resting Teams: {resting_players}")
        else:
            logging.debug(f"[Info] Manual Court allocation: {court_assignments}")
            logging.debug(f"[Info] Manual Resting Players: {resting_players}")

        return jsonify({
            'court_assignments': court_assignments,
            'resting_players': resting_players,
            'court_labels': [f'Court {num}' for num in court_numbers],
            'status': 'Manual assignment successful',
            'play_mode': play_mode
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

@app.route('/reset', methods=['POST'])
def reset_history():
    global rest_history, team_rest_history, round_counter, last_logged_round
    session.clear()
    rest_history = {}
    team_rest_history = {}
    round_counter = 1
    last_logged_round = 0

    log_file = get_data_file_path('match_history_log.csv')
    
    if os.path.isfile(log_file):
        with open(log_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Round', 'Timestamp', 'Location', 'Players', 'Duration (min)', 'Status', 'Shuttle Used', 'Assignment Type', 'Play Mode'])

    logging.debug("[ALERT] History, session, and CSV log cleared.")
    return jsonify({'status': 'reset successful'})

@app.route('/debug')
def debug_templates():
    template_dir = app.template_folder
    static_dir = app.static_folder
    base = get_base_path()
    
    debug_info = {
        'frozen': getattr(sys, 'frozen', False),
        'base_path': base,
        'internal_path': internal_path,
        'template_folder': template_dir,
        'static_folder': static_dir,
        'templates_exist': os.path.exists(template_dir) if template_dir else False,
        'license_template_exists': os.path.exists(os.path.join(template_dir, 'license.html')) if template_dir else False,
        'index_template_exists': os.path.join(template_dir, 'index.html') if template_dir else False,
        'working_directory': os.getcwd(),
        'sys_path': sys.path[:5],  # First 5 entries
        'files_in_templates': os.listdir(template_dir) if os.path.exists(template_dir) else []
    }
    
    return jsonify(debug_info)

@app.route('/save_selection', methods=['POST'])
def save_selection():
    data = request.get_json()
    mode = data.get('mode')
    selected = data.get('selected', [])

    filename = 'selected_players.csv' if mode == 'players' else 'selected_teams.csv'
    filepath = get_data_file_path(filename)
    
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        for item in selected:
            if isinstance(item, list):
                writer.writerow(item)
            else:
                writer.writerow([item])
    return jsonify({'status': 'ok'})


@app.route('/get_selection/<mode>')
def get_selection(mode):
    filename = 'selected_players.csv' if mode == 'players' else 'selected_teams.csv'
    filepath = get_data_file_path(filename)
    
    if not os.path.exists(filepath):
        return jsonify({'selected': []})

    selected = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if row:  # Make sure row is not empty
                if mode == 'teams':
                    selected.append(row)
                else:
                    # For players, keep the full string with pair info
                    selected.append(row[0] if row[0] else '')
    
    return jsonify({'selected': selected})

@app.route('/get_players_with_pairs')
def get_players_with_pairs():
    player_file = get_resource_path('Players.csv')
    players = []

    if os.path.exists(player_file):
        with open(player_file, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if row and row[0].strip():
                    # Keep the full string with pair info if present
                    players.append(row[0].strip())

    return jsonify({'players': players})

@app.route('/report')
def report():
    from datetime import date
    
    selected_date = request.args.get('date', date.today().strftime('%Y-%m-%d'))
    settings = report_manager.get_report_settings()
    
    try:
        court_hire_param = request.args.get('court_hire')
        if court_hire_param is not None and court_hire_param != '':
            court_hire_charge = float(court_hire_param)
        else:
            court_hire_charge = settings.get('default_court_hire', 0.0)
    except (ValueError, TypeError):
        court_hire_charge = settings.get('default_court_hire', 0.0)
    
    # Get shuttle count and other expenses
    try:
        shuttle_count = int(request.args.get('shuttle_count', 0))
    except (ValueError, TypeError):
        shuttle_count = 0
    
    try:
        other_expenses = float(request.args.get('other_expenses', 0.0))
    except (ValueError, TypeError):
        other_expenses = 0.0
    
    summary = report_manager.get_date_summary(selected_date)
    costs = report_manager.calculate_player_costs(
        selected_date, court_hire_charge, shuttle_count, other_expenses
    )
    
    return render_template('report.html',
                         selected_date=selected_date,
                         court_hire_charge=court_hire_charge,
                         shuttle_count=shuttle_count,
                         other_expenses=other_expenses,
                         summary=summary,
                         costs=costs,
                         settings=settings)

@app.route('/export_report_csv')
def export_report_csv():
    from flask import Response
    import io
    
    selected_date = request.args.get('date')
    try:
        court_hire = float(request.args.get('court_hire', 0))
        shuttle_count = int(request.args.get('shuttle_count', 0))
        other_expenses = float(request.args.get('other_expenses', 0.0))
    except (ValueError, TypeError):
        court_hire = 0.0
        shuttle_count = 0
        other_expenses = 0.0
    
    costs = report_manager.calculate_player_costs(
        selected_date, court_hire, shuttle_count, other_expenses
    )
    summary = report_manager.get_date_summary(selected_date)
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Headers
    writer.writerow(['BadminCAB Session Report'])
    writer.writerow(['Date:', selected_date])
    writer.writerow([])
    writer.writerow(['Summary Statistics'])
    writer.writerow(['Total Rounds:', summary['total_rounds']])
    writer.writerow(['Total Matches:', summary['total_matches']])
    writer.writerow(['Total Players:', summary['total_players']])
    writer.writerow(['Shuttles Used:', shuttle_count])  # Changed from summary['total_shuttles']
    writer.writerow([])
    
    # Cost breakdown
    writer.writerow(['Court Hire Charge:', f"${court_hire:.2f}"])
    writer.writerow(['Shuttles Cost:', f"${costs['total_shuttle_cost']:.2f}"])
    writer.writerow(['Other Expenses:', f"${other_expenses:.2f}"])
    writer.writerow(['Total Base Cost:', f"${costs['total_base_cost']:.2f}"])
    writer.writerow([])
    
    # Player costs
    writer.writerow(['Player Name', 'Type', 'Sessions Played', 'Shuttle Share', 'Total Cost'])
    for player in costs['players']:
        writer.writerow([
            player['name'],
            player['type'].upper(),
            player['sessions'],
            f"${player['shuttle_share']:.2f}",
            f"${player['cost']:.2f}"
        ])
    
    writer.writerow([])
    writer.writerow(['Financial Summary'])
    writer.writerow(['Casual Charges:', f"${costs['total_casual_charges']:.2f}"])
    writer.writerow(['Full Member Split:', f"${costs['remaining_for_full_members']:.2f}"])
    writer.writerow(['Total Collected:', f"${costs['total_collected']:.2f}"])
    
    output.seek(0)
    
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=BadminCAB_Report_{selected_date}.csv'}
    )


@app.route('/get_players_for_report')
def get_players_for_report():
    """Get players with their types for management"""
    players = report_manager.get_players_with_types()
    logging.debug(f"Loaded {len(players)} players for report management")
    return jsonify({'players': players})

@app.route('/save_player_types', methods=['POST'])
def save_player_types():
    """Save player types"""
    data = request.json
    player_types = data.get('player_types', {})
    
    logging.debug(f"Saving player types: {player_types}")
    success = report_manager.save_player_types(player_types)
    return jsonify({'success': success})

@app.route('/save_report_settings', methods=['POST'])
def save_report_settings():
    """Save report settings"""
    data = request.json
    
    # Create settings dict with all values
    settings = {
        'casual_charge_type': data.get('casual_charge_type', 'fixed'),
        'casual_charge_per_session': float(data.get('casual_charge_per_session', 10.0)),
        'shuttle_cost': float(data.get('shuttle_cost', 3.0)),
        'default_court_hire': float(data.get('default_court_hire', 0.0))
    }
    
    logging.debug(f"Saving report settings: {settings}")
    success = report_manager.save_report_settings(settings)
    
    if success:
        logging.info("Report settings saved successfully")
    else:
        logging.error("Failed to save report settings")
    
    return jsonify({'success': success})


#Perplexity additions

def get_settings_file_path():
    """Get path for match settings file"""
    return os.path.join(internal_path, 'match_settings.csv')

def get_default_match_settings():
    """Return default match settings"""
    return {
        'play_mode': 'Doubles',
        'court_numbers': '',
        'match_duration': '10',
        'break_duration': '20',
        'selected_players': '',
        'shuttle_count': '0'
    }

@app.route('/get_match_settings', methods=['GET'])
def get_match_settings():
    """Load match settings from CSV"""
    settings_file = get_settings_file_path()
    
    # If file doesn't exist, create it with defaults
    if not os.path.exists(settings_file):
        default_settings = get_default_match_settings()
        try:
            os.makedirs(os.path.dirname(settings_file), exist_ok=True)
            with open(settings_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(default_settings.keys()))
                writer.writeheader()
                writer.writerow(default_settings)
        except Exception as e:
            logging.error(f"Error creating settings file: {e}")
        return jsonify(default_settings)
    
    # Load existing settings
    try:
        with open(settings_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Return first row (only one row of settings)
                settings = get_default_match_settings()
                settings.update(row)
                return jsonify(settings)
        
        # If file is empty, return defaults
        return jsonify(get_default_match_settings())
        
    except Exception as e:
        logging.error(f"Error reading settings file: {e}")
        return jsonify(get_default_match_settings())

@app.route('/set_match_settings', methods=['POST'])
def set_match_settings():
    """Save match settings to CSV"""
    settings_file = get_settings_file_path()
    data = request.json
    
    # Prepare settings with defaults for missing fields
    settings = get_default_match_settings()
    settings.update({
        'play_mode': data.get('play_mode', 'Doubles'),
        'court_numbers': data.get('court_numbers', ''),
        'match_duration': data.get('match_duration', '10'),
        'break_duration': data.get('break_duration', '20'),
        'selected_players': data.get('selected_players', ''),
        'shuttle_count': data.get('shuttle_count', '0')
    })
    
    try:
        os.makedirs(os.path.dirname(settings_file), exist_ok=True)
        with open(settings_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(settings.keys()))
            writer.writeheader()
            writer.writerow(settings)
        
        logging.info(f"Match settings saved: {settings}")
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error saving settings: {e}")
        return jsonify({'success': False, 'error': str(e)})
    


####################################################################################################################################
# Accounts management routes
####################################################################################################################################

@app.route('/accounts')
def accounts_page():
    """Main accounts management page"""
    try:
        # Get all accounts
        accounts = accounts_manager.get_all_accounts()
        
        # Get all players
        all_players = accounts_manager.get_all_players()
        
        # Calculate statistics
        total_outstanding = sum(float(acc['outstanding_balance']) for acc in accounts)
        total_collected = sum(float(acc['total_payments']) for acc in accounts)
        
        # Get subscription statistics
        active_subscriptions = 0
        expired_subscriptions = 0
        
        for player in all_players:
            if player['type'] == 'full':
                sub = accounts_manager.get_player_subscription(player['name'])
                if sub:
                    if sub['status'] == 'active':
                        active_subscriptions += 1
                    else:
                        expired_subscriptions += 1
        
        return render_template('accounts.html',
                             accounts=accounts,
                             all_players=all_players,
                             total_outstanding=f"{total_outstanding:.2f}",
                             total_collected=f"{total_collected:.2f}",
                             active_subscriptions=active_subscriptions,
                             expired_subscriptions=expired_subscriptions)
    
    except Exception as e:
        logging.error(f"Error loading accounts page: {e}")
        return render_template('accounts.html',
                             accounts=[],
                             all_players=[],
                             total_outstanding="0.00",
                             total_collected="0.00",
                             active_subscriptions=0,
                             expired_subscriptions=0)


@app.route('/record_payment', methods=['POST'])
def record_payment():
    """Record a payment from a player"""
    try:
        data = request.json
        player = data.get('player')
        amount = float(data.get('amount', 0))
        method = data.get('method', 'cash')
        notes = data.get('notes', '')
        payment_date = data.get('payment_date', None)  # Get payment date
        
        if not player or amount <= 0:
            return jsonify({'success': False, 'error': 'Invalid payment data'})
        
        # Validate date format if provided
        if payment_date:
            try:
                datetime.strptime(payment_date, '%Y-%m-%d')
            except ValueError:
                return jsonify({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD'})
        
        success, result = accounts_manager.add_payment(player, amount, method, notes, payment_date)
        
        if success:
            logging.info(f"Payment recorded: {player} - ${amount} on {payment_date or 'today'}")
            return jsonify({'success': True, 'transaction_id': result})
        else:
            return jsonify({'success': False, 'error': result})
    
    except Exception as e:
        logging.error(f"Error recording payment: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/add_subscription', methods=['POST'])
def add_subscription():
    """Add or renew a subscription"""
    try:
        data = request.json
        player = data.get('player')
        sub_type = data.get('type')
        duration = int(data.get('duration', 1))
        amount = float(data.get('amount', 0))
        auto_renew = data.get('autoRenew', False)
        start_date = data.get('start_date', None)  # Get start date if provided
        
        if not player or amount <= 0:
            return jsonify({'success': False, 'error': 'Invalid subscription data'})
        
        # Validate date format if provided
        if start_date:
            try:
                datetime.strptime(start_date, '%Y-%m-%d')
            except ValueError:
                return jsonify({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD'})
        
        success, result = accounts_manager.add_subscription(
            player, sub_type, duration, amount, auto_renew, start_date
        )
        
        if success:
            logging.info(f"Subscription added: {player} - {sub_type} - ${amount}")
            return jsonify({'success': True, 'expiry_date': result})
        else:
            return jsonify({'success': False, 'error': result})
    
    except Exception as e:
        logging.error(f"Error adding subscription: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/add_shared_purchase', methods=['POST'])
def add_shared_purchase():
    """Add a shared purchase"""
    try:
        data = request.json
        item = data.get('item')
        amount = float(data.get('amount', 0))
        players = data.get('players', [])
        description = data.get('description', '')
        purchase_date = data.get('purchase_date', None)  # Get purchase date
        
        if not item or amount <= 0 or not players:
            return jsonify({'success': False, 'error': 'Invalid purchase data'})
        
        # Validate date format if provided
        if purchase_date:
            try:
                datetime.strptime(purchase_date, '%Y-%m-%d')
            except ValueError:
                return jsonify({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD'})
        
        success, result = accounts_manager.add_shared_purchase(
            item, amount, players, description, purchase_date
        )
        
        if success:
            logging.info(f"Shared purchase added: {item} - ${amount} on {purchase_date or 'today'} split between {len(players)} players")
            return jsonify({'success': True, 'purchase_id': result})
        else:
            return jsonify({'success': False, 'error': result})
    
    except Exception as e:
        logging.error(f"Error adding shared purchase: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/get_transactions')
def get_transactions():
    """Get filtered transactions"""
    try:
        player = request.args.get('player', '')
        trans_type = request.args.get('type', '')
        category = request.args.get('category', '')
        start_date = request.args.get('startDate', '')
        end_date = request.args.get('endDate', '')
        
        # Get all transactions if no player specified
        if player:
            transactions = accounts_manager.get_player_transactions(
                player, start_date, end_date, trans_type, category
            )
        else:
            # Get all transactions
            all_players = accounts_manager.get_all_players()
            transactions = []
            for p in all_players:
                player_trans = accounts_manager.get_player_transactions(
                    p['name'], start_date, end_date, trans_type, category
                )
                transactions.extend(player_trans)
            
            # Sort by date
            transactions.sort(key=lambda x: x['date'], reverse=True)
        
        return jsonify({'success': True, 'transactions': transactions})
    
    except Exception as e:
        logging.error(f"Error getting transactions: {e}")
        return jsonify({'success': False, 'error': str(e), 'transactions': []})


@app.route('/get_subscriptions')
def get_subscriptions():
    """Get all subscriptions"""
    try:
        all_players = accounts_manager.get_all_players()
        subscriptions = []
        
        for player in all_players:
            if player['type'] == 'full':
                sub = accounts_manager.get_player_subscription(player['name'])
                if sub:
                    subscriptions.append(sub)
        
        # Sort by expiry date
        subscriptions.sort(key=lambda x: x['expiry_date'])
        
        return jsonify({'success': True, 'subscriptions': subscriptions})
    
    except Exception as e:
        logging.error(f"Error getting subscriptions: {e}")
        return jsonify({'success': False, 'error': str(e), 'subscriptions': []})


@app.route('/get_purchases')
def get_purchases():
    """Get all shared purchases"""
    try:
        purchases = []
        purchases_file = accounts_manager.purchases_file
        
        if os.path.exists(purchases_file):
            with open(purchases_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                purchases = list(reader)
        
        # Sort by date (newest first)
        purchases.sort(key=lambda x: x['date'], reverse=True)
        
        return jsonify({'success': True, 'purchases': purchases})
    
    except Exception as e:
        logging.error(f"Error getting purchases: {e}")
        return jsonify({'success': False, 'error': str(e), 'purchases': []})


@app.route('/get_player_summary')
def get_player_summary():
    """Get complete account summary for a player"""
    try:
        player = request.args.get('player', '')
        
        if not player:
            return jsonify({'success': False, 'error': 'Player name required'})
        
        summary = accounts_manager.get_player_account_summary(player)
        
        if summary:
            return jsonify({'success': True, 'summary': summary})
        else:
            return jsonify({'success': False, 'error': 'Player not found'})
    
    except Exception as e:
        logging.error(f"Error getting player summary: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/export_player_statement')
def export_player_statement():
    """Export player statement to CSV"""
    try:
        player = request.args.get('player', '')
        
        if not player:
            return jsonify({'success': False, 'error': 'Player name required'})
        
        from flask import Response
        import io
        
        # Generate CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(['BadminCAB Account Statement'])
        writer.writerow(['Player:', player])
        writer.writerow(['Date:', datetime.now().strftime('%Y-%m-%d')])
        writer.writerow([])
        
        # Get summary
        summary = accounts_manager.get_player_account_summary(player)
        if summary:
            account = summary['account']
            
            writer.writerow(['Account Summary'])
            writer.writerow(['Total Charges:', f"${account['total_charges']}"])
            writer.writerow(['Total Payments:', f"${account['total_payments']}"])
            writer.writerow(['Outstanding Balance:', f"${account['outstanding_balance']}"])
            writer.writerow([])
            
            # Transactions
            writer.writerow(['Date', 'Type', 'Category', 'Amount', 'Description', 'Status'])
            for trans in summary['recent_transactions']:
                writer.writerow([
                    trans['date'],
                    trans['type'],
                    trans['category'],
                    f"${trans['amount']}",
                    trans['description'],
                    trans['status']
                ])
        
        output.seek(0)
        
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename=Statement_{player}_{datetime.now().strftime("%Y%m%d")}.csv'}
        )
    
    except Exception as e:
        logging.error(f"Error exporting statement: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/post_session_charges', methods=['POST'])
def post_session_charges():
    """
    Automatically post session charges after a session
    This can be called from the report generation
    """
    try:
        data = request.json
        session_date = data.get('session_date')
        charges = data.get('charges')  # Dictionary: {player_name: amount}
        
        if not session_date or not charges:
            return jsonify({'success': False, 'error': 'Invalid data'})
        
        results = accounts_manager.add_session_charges(session_date, charges)
        
        success_count = sum(1 for _, success, _ in results if success)
        
        logging.info(f"Posted session charges for {session_date}: {success_count}/{len(results)} successful")
        
        return jsonify({
            'success': True,
            'posted': success_count,
            'total': len(results),
            'results': results
        })
    
    except Exception as e:
        logging.error(f"Error posting session charges: {e}")
        return jsonify({'success': False, 'error': str(e)})

####################################################################################################################################
# Accounts Import and Export routes
####################################################################################################################################

@app.route('/accounts/import_export')
def accounts_import_export_page():
    """Import/Export page for bulk transaction management"""
    try:
        # Get current summary
        summary = accounts_import_export.get_import_summary()
        
        return render_template('accounts_import.html',
                             summary=summary)
    
    except Exception as e:
        logging.error(f"Error loading import/export page: {e}")
        return render_template('accounts_import.html',
                             summary={})


@app.route('/export_transactions_template', methods=['GET'])
def export_transactions_template():
    """Export a template CSV file for bulk transaction entry"""
    try:
        success, message = accounts_import_export.export_transactions_template()
        
        if success:
            # Send file for download
            template_path = os.path.join(accounts_manager.bin_path, 'transactions_template.csv')
            
            from flask import send_file
            return send_file(
                template_path,
                as_attachment=True,
                download_name='transactions_template.csv',
                mimetype='text/csv'
            )
        else:
            return jsonify({'success': False, 'error': message})
    
    except Exception as e:
        logging.error(f"Error exporting template: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/import_transactions', methods=['POST'])
def import_transactions():
    """Import transactions from uploaded CSV or pasted content"""
    try:
        data = request.json
        csv_content = data.get('csv_content', '')
        source_type = data.get('source_type', 'manual')  # 'manual' or 'file'
        
        if not csv_content:
            return jsonify({
                'success': False,
                'error': 'No CSV content provided'
            })
        
        # Validate and import
        success, imported, errors, summary = accounts_import_export.validate_and_import(
            csv_content, source_type
        )
        
        if success:
            return jsonify({
                'success': True,
                'imported': imported,
                'errors': errors,
                'summary': summary,
                'message': f'Successfully imported {imported} transactions'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Import failed',
                'errors': errors,
                'summary': summary
            })
    
    except Exception as e:
        logging.error(f"Error importing transactions: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/rebuild_accounts', methods=['POST'])
def rebuild_accounts():
    """Rebuild player_accounts.csv from transactions.csv"""
    try:
        success, message, accounts = accounts_import_export.rebuild_accounts_from_transactions()
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'accounts_count': len(accounts)
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            })
    
    except Exception as e:
        logging.error(f"Error rebuilding accounts: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/export_all_accounts', methods=['GET'])
def export_all_accounts():
    """Export all account data as a backup"""
    try:
        success, message = accounts_import_export.export_all_data()
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            })
    
    except Exception as e:
        logging.error(f"Error exporting accounts: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/download_transactions_csv', methods=['GET'])
def download_transactions_csv():
    """Download current transactions.csv file"""
    try:
        transactions_file = accounts_manager.transactions_file
        
        if not os.path.exists(transactions_file):
            return jsonify({'success': False, 'error': 'No transactions file found'})
        
        from flask import send_file
        return send_file(
            transactions_file,
            as_attachment=True,
            download_name=f'transactions_{datetime.now().strftime("%Y%m%d")}.csv',
            mimetype='text/csv'
        )
    
    except Exception as e:
        logging.error(f"Error downloading transactions: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/upload_transactions_file', methods=['POST'])
def upload_transactions_file():
    """Upload a transactions CSV file for import"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'error': 'File must be CSV format'})
        
        # Read file content
        csv_content = file.read().decode('utf-8')
        
        # Validate and import
        success, imported, errors, summary = accounts_import_export.validate_and_import(
            csv_content, 'manual'
        )
        
        if success:
            return jsonify({
                'success': True,
                'imported': imported,
                'errors': errors,
                'summary': summary,
                'message': f'Successfully imported {imported} transactions from {file.filename}'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Import failed',
                'errors': errors
            })
    
    except Exception as e:
        logging.error(f"Error uploading file: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/get_import_summary', methods=['GET'])
def get_import_summary():
    """Get summary of current transaction data"""
    try:
        summary = accounts_import_export.get_import_summary()
        return jsonify({'success': True, 'summary': summary})
    
    except Exception as e:
        logging.error(f"Error getting summary: {e}")
        return jsonify({'success': False, 'error': str(e)})

####################################################################################################################################
# Email handling routes
####################################################################################################################################
@app.route('/email_statement', methods=['POST'])
def email_statement():
    """Email account statement to player"""
    try:
        data = request.json
        player = data.get('player')
        email = data.get('email')
        
        if not player or not email:
            return jsonify({'success': False, 'error': 'Player and email required'})
        
        # Check if email is configured
        if not email_service.is_configured():
            return jsonify({
                'success': False,
                'error': 'Email is not configured. Please configure email settings first.',
                'needs_config': True
            })
        
        # Generate statement text
        statement = accounts_manager.generate_statement_text(player, include_paid=False)
        
        # Send email
        success, message = email_service.send_statement(player, email, statement)
        
        if success:
            logging.info(f"Statement emailed to {email} for {player}")
            return jsonify({'success': True, 'message': message})
        else:
            # Return statement text as fallback
            return jsonify({
                'success': False,
                'error': message,
                'statement': statement
            })
    
    except Exception as e:
        logging.error(f"Error emailing statement: {e}")
        return jsonify({'success': False, 'error': str(e)})


# Add new routes for email configuration:

@app.route('/email_config')
def email_config_page():
    """Email configuration page"""
    config = email_config.get_email_config()
    return render_template('email_config.html', config=config)


@app.route('/save_email_config', methods=['POST'])
def save_email_config():
    """Save email configuration"""
    try:
        data = request.json
        sender_email = data.get('sender_email', '').strip()
        sender_password = data.get('sender_password', '').strip()
        
        if not sender_email or not sender_password:
            return jsonify({
                'success': False,
                'error': 'Email and password are required'
            })
        
        # Save configuration
        success, message = email_config.save_email_config(sender_email, sender_password)
        
        if success:
            # Reload email service with new config
            email_service._load_config()
            
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            })
    
    except Exception as e:
        logging.error(f"Error saving email config: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/test_email_config', methods=['POST'])
def test_email_config():
    """Test email configuration"""
    try:
        data = request.json
        sender_email = data.get('sender_email', '').strip()
        sender_password = data.get('sender_password', '').strip()
        
        if sender_email and sender_password:
            # Test with provided credentials
            success, message = email_config.test_email_connection(sender_email, sender_password)
        else:
            # Test with saved credentials
            success, message = email_service.test_connection()
        
        return jsonify({
            'success': success,
            'message': message
        })
    
    except Exception as e:
        logging.error(f"Error testing email: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/get_email_config', methods=['GET'])
def get_email_config():
    """Get current email configuration"""
    try:
        config = email_config.get_email_config()
        return jsonify({
            'success': True,
            'config': config
        })
    except Exception as e:
        logging.error(f"Error getting email config: {e}")
        return jsonify({'success': False, 'error': str(e)})
    
    ################################################################### End of Program ##############################################################################