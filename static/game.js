document.addEventListener('DOMContentLoaded', function() {
    const board = document.getElementById('board');
    const cells = document.querySelectorAll('.cell');
    const turnIndicator = document.getElementById('turn-indicator');
    const message = document.getElementById('message');
    const resetBtn = document.getElementById('reset-btn');
    const statusDiv = document.getElementById('status');

    const roomId = window.roomId;
    const playerName = window.playerName;
    const symbolChoice = window.symbolChoice;

    const socket = io();

    let currentPlayerId = null;
    let players = {};

    function updateBoard(data) {
        data.board.forEach((symbol, index) => {
            cells[index].textContent = symbol;
        });

        if (data.winner) {
            const winnerName = players[data.winner].name;
            message.textContent = `${winnerName} wins!`;
            if (data.winning_positions) {
                data.winning_positions.forEach(pos => {
                    cells[pos].classList.add('winning');
                });
            }
            resetBtn.style.display = 'block';
        } else if (data.draw) {
            message.textContent = "It's a draw!";
            resetBtn.style.display = 'block';
        } else {
            const currentPlayerName = players[data.current_turn].name;
            turnIndicator.textContent = `${currentPlayerName}'s turn`;
        }
    }

    socket.on('player_joined', function(data) {
        currentPlayerId = data.player_id;
        players = data.game_state.players;
        statusDiv.textContent = `Players: ${players.player1.name} (${players.player1.symbol}) vs ${players.player2 ? players.player2.name + ' (' + players.player2.symbol + ')' : 'Waiting...'}`;
        if (Object.keys(players).length === 2) {
            statusDiv.style.display = 'none';
            turnIndicator.style.display = 'block';
            updateBoard(data.game_state);
        }
    });

    socket.on('move_made', function(data) {
        updateBoard(data);
    });

    socket.on('game_reset', function(data) {
        cells.forEach(cell => {
            cell.textContent = '';
            cell.classList.remove('winning');
        });
        message.textContent = '';
        updateBoard(data);
    });

    socket.on('player_disconnected', function(data) {
        message.textContent = data.message;
        // Disable further moves
        cells.forEach(cell => cell.style.pointerEvents = 'none');
    });

    cells.forEach(cell => {
        cell.addEventListener('click', function() {
            if (currentPlayerId && players[currentPlayerId] && players[players.player1 ? 'player1' : 'player2'] && !message.textContent) {
                const position = parseInt(this.dataset.index);
                socket.emit('make_move', { room: roomId, position: position });
            }
        });
    });

    resetBtn.addEventListener('click', function() {
        socket.emit('reset_game', { room: roomId });
    });

    // Join the room
    socket.emit('join', { room: roomId, player_name: playerName, symbol_choice: symbolChoice });
});