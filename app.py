from flask import Flask, render_template, request, session, jsonify
from flask_socketio import SocketIO, join_room, emit, leave_room
import uuid

app = Flask(__name__)
app.secret_key = 'matrix_secret_key'  # Change this in production
socketio = SocketIO(app)

# Store game states per room
games = {}

def check_winner(board):
    wins = [
        [0,1,2], [3,4,5], [6,7,8],  # rows
        [0,3,6], [1,4,7], [2,5,8],  # cols
        [0,4,8], [2,4,6]  # diags
    ]
    for win in wins:
        if board[win[0]] == board[win[1]] == board[win[2]] != '':
            return win
    return None

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/generate_room')
def generate_room():
    room_id = str(uuid.uuid4())[:8]  # Short unique ID
    return jsonify({'room_id': room_id})

@app.route('/game/<room_id>')
def game(room_id):
    if room_id not in games:
        games[room_id] = {
            'board': [''] * 9,
            'current_turn': 'player1',
            'winner': None,
            'draw': False,
            'winning_positions': None,
            'players': {},
            'player_count': 0
        }
    return render_template('game.html', room_id=room_id)

@socketio.on('join')
def on_join(data):
    room = data['room']
    player_name = data['player_name']
    symbol_choice = data['symbol_choice']
    join_room(room)
    game = games.get(room)
    if game:
        if game['player_count'] < 2:
            player_id = 'player1' if game['player_count'] == 0 else 'player2'
            game['players'][player_id] = {
                'name': player_name,
                'symbol': symbol_choice if player_id == 'player1' else ('O' if symbol_choice == 'X' else 'X'),
                'sid': request.sid
            }
            game['player_count'] += 1
            emit('player_joined', {
                'player_id': player_id,
                'name': player_name,
                'symbol': game['players'][player_id]['symbol'],
                'game_state': {
                    'board': game['board'],
                    'current_turn': game['current_turn'],
                    'winner': game['winner'],
                    'draw': game['draw'],
                    'winning_positions': game['winning_positions'],
                    'players': {pid: {name: p['name'], symbol: p['symbol']} for pid, p in game['players'].items()}
                }
            }, room=room)
        else:
            emit('room_full', room=request.sid)

@socketio.on('make_move')
def on_make_move(data):
    room = data['room']
    position = data['position']
    game = games.get(room)
    if game and not game['winner'] and not game['draw'] and game['board'][position] == '':
        current_player = game['current_turn']
        symbol = game['players'][current_player]['symbol']
        game['board'][position] = symbol
        winning_positions = check_winner(game['board'])
        if winning_positions:
            game['winner'] = current_player
            game['winning_positions'] = winning_positions
        elif '' not in game['board']:
            game['draw'] = True
        else:
            game['current_turn'] = 'player2' if current_player == 'player1' else 'player1'
        emit('move_made', {
            'board': game['board'],
            'current_turn': game['current_turn'],
            'winner': game['winner'],
            'draw': game['draw'],
            'winning_positions': game['winning_positions']
        }, room=room)

@socketio.on('reset_game')
def on_reset_game(data):
    room = data['room']
    game = games.get(room)
    if game:
        game['board'] = [''] * 9
        game['current_turn'] = 'player1'
        game['winner'] = None
        game['draw'] = False
        game['winning_positions'] = None
        emit('game_reset', {
            'board': game['board'],
            'current_turn': game['current_turn'],
            'winner': game['winner'],
            'draw': game['draw'],
            'winning_positions': game['winning_positions']
        }, room=room)

@socketio.on('disconnect')
def on_disconnect():
    # Find the room and notify other player
    for room, game in games.items():
        for player_id, player in game['players'].items():
            if request.sid in player.get('sid', []):
                emit('player_disconnected', {'message': 'Matrix Connection Lost'}, room=room, skip_sid=request.sid)
                break

if __name__ == '__main__':
    socketio.run(app, debug=True)
