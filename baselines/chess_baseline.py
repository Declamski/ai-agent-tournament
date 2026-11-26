"""Chess baseline: our first strategy, kept to measure chess_agent.py against.

Fixed-depth alpha-beta (depth 2), material only, no quiescence search,
no move ordering, no iterative deepening. Ties are broken at random.
If the clock drops below 1 second it plays a random legal move.
"""
import random

import chess

VALUES = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
MATE = 100000
DEPTH = 2


def material(board):
    """Material balance from White's point of view."""
    if board.is_checkmate():
        return -MATE if board.turn == chess.WHITE else MATE
    if board.is_game_over():
        return 0
    return sum(VALUES[p.piece_type] * (1 if p.color == chess.WHITE else -1) for p in board.piece_map().values())


def alphabeta(board, depth, alpha, beta):
    if depth == 0 or board.is_game_over():
        return material(board)
    if board.turn == chess.WHITE:
        value = -float("inf")
        for move in board.legal_moves:
            board.push(move)
            value = max(value, alphabeta(board, depth - 1, alpha, beta))
            board.pop()
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return value
    value = float("inf")
    for move in board.legal_moves:
        board.push(move)
        value = min(value, alphabeta(board, depth - 1, alpha, beta))
        board.pop()
        beta = min(beta, value)
        if alpha >= beta:
            break
    return value


def act(observation):
    legal = observation["legal_moves"]
    if observation.get("time_remaining_s", 5.0) < 1.0:
        return {"move": random.choice(legal)}
    board = chess.Board(observation["fen"])
    sign = 1 if board.turn == chess.WHITE else -1
    best_moves, best_score = [], None
    for move in board.legal_moves:
        board.push(move)
        score = sign * alphabeta(board, DEPTH - 1, -float("inf"), float("inf"))
        board.pop()
        if best_score is None or score > best_score:
            best_moves, best_score = [move.uci()], score
        elif score == best_score:
            best_moves.append(move.uci())
    return {"move": random.choice(best_moves)}
