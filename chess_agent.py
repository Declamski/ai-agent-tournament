"""Chess agent. Team: <your team name>

How it works, in four parts:

1. EVALUATION  evaluate_board() scores a position from White's point of view:
               material + piece-square tables (where each piece likes to stand)
               + bishop pair + "mop-up" (in a won endgame, push the enemy king
               to the edge and walk our king towards it so we can actually mate).
2. SEARCH      negamax with alpha-beta pruning (minimax written for "the side to
               move", so one function handles both colours).
               At depth 0 we run a short quiescence search (captures only), so we
               never stop the search in the middle of an exchange.
3. ORDERING    good moves first makes alpha-beta prune much more: previous best
               move, then captures (most valuable victim / least valuable attacker),
               then "killer" quiet moves that caused a cutoff at the same depth.
4. TIME        we only get 5 seconds for the WHOLE game. Each move gets a slice of
               the remaining clock. Iterative deepening searches depth 1, 2, 3 ...
               until the slice is used up, and we play the best move of the deepest
               finished search.

evaluate(), minimax() and alphabeta() at the bottom are the plain versions that
check_requirements() tests.
"""
import time

import chess

# ---------------------------------------------------------------------------------
# 1. Evaluation
# ---------------------------------------------------------------------------------

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

MATE_SCORE = 100000  # larger than any material score

# Piece-square tables ("Simplified Evaluation Function", Tomasz Michniewski).
# Written from White's side, as you look at the board: first row = rank 8, last row = rank 1.
PAWN_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
]
KNIGHT_TABLE = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]
BISHOP_TABLE = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]
ROOK_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0,
]
QUEEN_TABLE = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]
KING_MIDDLEGAME_TABLE = [  # stay safe behind the pawns, castle
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20,
]
KING_ENDGAME_TABLE = [  # with few pieces left the king should be active, in the centre
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50,
]
TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
}


def table_index(square, color):
    """Index into a table above. White reads it flipped vertically (a1 is in the last row)."""
    return square ^ 56 if color == chess.WHITE else square


def is_endgame(board):
    """Endgame = no queens, or very little material besides the queens."""
    minor_and_major = 0
    for piece_type in (chess.KNIGHT, chess.BISHOP, chess.ROOK):
        minor_and_major += len(board.pieces(piece_type, chess.WHITE)) + len(board.pieces(piece_type, chess.BLACK))
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    return queens == 0 or minor_and_major <= 2


def evaluate_board(board):
    """Heuristic score in centipawns from White's point of view (positive = good for White)."""
    endgame = is_endgame(board)
    score = 0
    material = {chess.WHITE: 0, chess.BLACK: 0}

    for square, piece in board.piece_map().items():
        sign = 1 if piece.color == chess.WHITE else -1
        index = table_index(square, piece.color)
        if piece.piece_type == chess.KING:
            table = KING_ENDGAME_TABLE if endgame else KING_MIDDLEGAME_TABLE
            score += sign * table[index]
        else:
            material[piece.color] += PIECE_VALUES[piece.piece_type]
            score += sign * (PIECE_VALUES[piece.piece_type] + TABLES[piece.piece_type][index])

    # Bishop pair bonus.
    if len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2:
        score += 30
    if len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2:
        score -= 30

    # Mop-up: when one side is clearly winning in the endgame, help it deliver mate by
    # driving the losing king to the edge and bringing the winning king closer.
    if endgame:
        difference = material[chess.WHITE] - material[chess.BLACK]
        if abs(difference) >= 300:
            winner = chess.WHITE if difference > 0 else chess.BLACK
            my_king = board.king(winner)
            their_king = board.king(not winner)
            if my_king is not None and their_king is not None:
                file, rank = chess.square_file(their_king), chess.square_rank(their_king)
                centre_distance = max(3 - file, file - 4) + max(3 - rank, rank - 4)  # 0 (centre) .. 6 (corner)
                kings_distance = chess.square_distance(my_king, their_king)
                bonus = 10 * centre_distance + 4 * (14 - kings_distance)
                score += bonus if winner == chess.WHITE else -bonus

    return score


# ---------------------------------------------------------------------------------
# 2 + 3. Search used during the game: negamax alpha-beta, quiescence, move ordering
# ---------------------------------------------------------------------------------


class OutOfTime(Exception):
    pass


class Searcher:
    def __init__(self, board, deadline):
        self.board = board
        self.deadline = deadline
        self.nodes = 0
        self.root_stack = len(board.move_stack)  # how many moves deep the root position is
        self.killers = {}  # ply -> up to two quiet moves that caused a beta cutoff

    def check_time(self):
        self.nodes += 1
        if self.nodes % 256 == 0 and time.perf_counter() > self.deadline:
            raise OutOfTime()

    def score_for_side_to_move(self):
        score = evaluate_board(self.board)
        return score if self.board.turn == chess.WHITE else -score

    def move_order_key(self, move, ply, best_move):
        """Lower key = searched earlier."""
        if move == best_move:
            return -1000000
        board = self.board
        if board.is_capture(move):
            victim = board.piece_type_at(move.to_square) or chess.PAWN  # None means en passant
            attacker = board.piece_type_at(move.from_square)
            return -(10 * PIECE_VALUES[victim] - PIECE_VALUES[attacker]) - 10000  # MVV-LVA
        if move.promotion:
            return -9000
        if move in self.killers.get(ply, ()):
            return -5000
        return 0

    def ordered_moves(self, ply, best_move=None):
        return sorted(self.board.legal_moves, key=lambda m: self.move_order_key(m, ply, best_move))

    def quiescence(self, alpha, beta):
        """Only look at captures, so we do not stop the search halfway through an exchange."""
        self.check_time()
        stand_pat = self.score_for_side_to_move()
        if stand_pat >= beta:
            return stand_pat
        alpha = max(alpha, stand_pat)

        captures = [m for m in self.board.legal_moves if self.board.is_capture(m) or m.promotion == chess.QUEEN]
        captures.sort(key=lambda m: self.move_order_key(m, 0, None))
        for move in captures:
            self.board.push(move)
            score = -self.quiescence(-beta, -alpha)
            self.board.pop()
            if score >= beta:
                return score
            alpha = max(alpha, score)
        return alpha

    def negamax(self, depth, alpha, beta, ply):
        """Alpha-beta search. Returns the score for the side to move."""
        self.check_time()
        board = self.board

        # Draws by repetition or the fifty-move rule (only possible after 4 reversible plies).
        if ply > 0 and board.halfmove_clock >= 4:
            if board.halfmove_clock >= 100 or board.is_repetition(2):
                return 0

        moves = self.ordered_moves(ply)
        if not moves:
            if board.is_check():
                return -MATE_SCORE + ply  # checkmated: prefer being mated later, mating sooner
            return 0  # stalemate

        if depth <= 0:
            if board.is_check():
                depth = 1  # check extension: never stop the search while in check
            else:
                return self.quiescence(alpha, beta)

        best = -MATE_SCORE * 2
        for move in moves:
            board.push(move)
            score = -self.negamax(depth - 1, -beta, -alpha, ply + 1)
            board.pop()
            if score > best:
                best = score
            if score > alpha:
                alpha = score
            if alpha >= beta:  # cutoff: the opponent will never allow this line
                if not board.is_capture(move):
                    killers = self.killers.setdefault(ply, [])
                    if move not in killers:
                        killers.insert(0, move)
                        del killers[2:]
                break
        return best

    def search_root(self, depth, previous_best):
        """Search every root move to `depth`. Returns (best_move, score).
        If time runs out midway, returns the best move found so far in this iteration."""
        alpha, beta = -MATE_SCORE * 2, MATE_SCORE * 2
        best_move, best_score = None, -MATE_SCORE * 2
        try:
            for move in self.ordered_moves(0, previous_best):
                self.board.push(move)
                score = -self.negamax(depth - 1, -beta, -alpha, 1)
                self.board.pop()
                if score > best_score:
                    best_move, best_score = move, score
                alpha = max(alpha, score)
        except OutOfTime:
            # The board may be several moves deep: undo back to the root.
            while len(self.board.move_stack) > self.root_stack:
                self.board.pop()
            # The previous best move was searched first, so any move that beat it is
            # genuinely better. If we did not even finish that first move, report nothing.
            return best_move, best_score, False
        return best_move, best_score, True


# ---------------------------------------------------------------------------------
# 4. Time management and the act() entry point
# ---------------------------------------------------------------------------------

SAFETY_RESERVE_S = 0.6   # never touch the last part of the clock (Colab can be slow)
MAX_DEPTH = 30


def time_for_this_move(observation):
    remaining = observation.get("time_remaining_s", 5.0) - SAFETY_RESERVE_S
    if remaining <= 0:
        return 0.0
    # Assume about 30 more moves are coming; this shrinks as the clock shrinks.
    return min(remaining / 30.0, 1.0)


def build_board(observation):
    """Replay the history so the board knows earlier positions (needed to see repetitions)."""
    board = chess.Board()
    try:
        for uci in observation.get("history", []):
            board.push_uci(uci)
        if board.fen().split(" ")[:4] == observation["fen"].split(" ")[:4]:
            return board
    except ValueError:
        pass
    return chess.Board(observation["fen"])


def choose_move(board, budget_s):
    start = time.perf_counter()
    legal = list(board.legal_moves)
    if len(legal) == 1 or budget_s <= 0.0:
        # Only one move, or no time at all: play the best capture by ordering, instantly.
        searcher = Searcher(board, start)
        return searcher.ordered_moves(0)[0]

    searcher = Searcher(board, start + budget_s)
    best_move = legal[0]
    for depth in range(1, MAX_DEPTH + 1):
        move, score, finished = searcher.search_root(depth, best_move)
        if move is not None:
            best_move = move
        if not finished:
            break
        if abs(score) >= MATE_SCORE - 100:
            break  # found a forced mate (or we are being mated): no need to go deeper
        # If the next depth will probably not finish in time, stop now and save clock.
        elapsed = time.perf_counter() - start
        if elapsed > budget_s * 0.5:
            break
    return best_move


def act(observation):
    """Called once per move. Returns {"move": "<uci>"}."""
    legal = observation["legal_moves"]
    try:
        board = build_board(observation)
        move = choose_move(board, time_for_this_move(observation)).uci()
        if move in legal:
            return {"move": move}
    except Exception:
        pass
    return {"move": legal[0]}  # safety net: never crash, never play an illegal move


# ---------------------------------------------------------------------------------
# Required algorithms. check_requirements() tests these.
# They use plain evaluate() at the leaves (no quiescence) so minimax and alpha-beta
# give exactly the same value.
# ---------------------------------------------------------------------------------


def evaluate(fen):
    """Heuristic score of a position, from White's point of view (higher favours White)."""
    board = chess.Board(fen)
    if board.is_checkmate():
        return -MATE_SCORE if board.turn == chess.WHITE else MATE_SCORE
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    return evaluate_board(board)


def _leaf_value(board):
    if board.is_checkmate():
        return -MATE_SCORE if board.turn == chess.WHITE else MATE_SCORE
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    return evaluate_board(board)


def minimax(fen, depth):
    """Plain minimax to a fixed depth. White maximises, Black minimises."""
    board = chess.Board(fen)
    nodes_visited = [0]  # a list so the inner function can update it

    def search(depth):
        nodes_visited[0] += 1
        if depth == 0 or board.is_game_over():
            return _leaf_value(board)
        values = []
        for move in board.legal_moves:
            board.push(move)
            values.append(search(depth - 1))
            board.pop()
        return max(values) if board.turn == chess.WHITE else min(values)

    value = search(depth)
    return {"value": value, "nodes": nodes_visited[0]}


def alphabeta(fen, depth):
    """The same search as minimax, but skips branches that cannot change the result.

    alpha = best score White is already guaranteed, beta = best score Black is already
    guaranteed. As soon as alpha >= beta the remaining moves of that node are pruned.
    """
    board = chess.Board(fen)
    nodes_visited = [0]

    def search(depth, alpha, beta):
        nodes_visited[0] += 1
        if depth == 0 or board.is_game_over():
            return _leaf_value(board)
        if board.turn == chess.WHITE:
            value = -float("inf")
            for move in board.legal_moves:
                board.push(move)
                value = max(value, search(depth - 1, alpha, beta))
                board.pop()
                alpha = max(alpha, value)
                if alpha >= beta:
                    break  # Black will never let the game get here
            return value
        value = float("inf")
        for move in board.legal_moves:
            board.push(move)
            value = min(value, search(depth - 1, alpha, beta))
            board.pop()
            beta = min(beta, value)
            if alpha >= beta:
                break  # White will never let the game get here
        return value

    value = search(depth, -float("inf"), float("inf"))
    return {"value": value, "nodes": nodes_visited[0]}
