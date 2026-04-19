#!/usr/bin/env python3
"""Chess Bot ~1200 ELO - Minimal Implementation"""

import copy
import threading
import tkinter as tk
from tkinter import messagebox
from typing import List, Tuple, Optional

# Piece values
PIECE_VAL = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}

# Piece-square tables (simplified)
PST = {
    'P': [
        [0,0,0,0,0,0,0,0], [50,50,50,50,50,50,50,50],
        [10,10,20,30,30,20,10,10], [5,5,10,25,25,10,5,5],
        [0,0,0,20,20,0,0,0], [5,-5,-10,0,0,-10,-5,5],
        [5,10,10,-20,-20,10,10,5], [0,0,0,0,0,0,0,0]
    ],
    'N': [
        [-50,-40,-30,-30,-30,-30,-40,-50], [-40,-20,0,5,5,0,-20,-40],
        [-30,5,10,15,15,10,5,-30], [-30,0,15,20,20,15,0,-30],
        [-30,5,15,20,20,15,5,-30], [-30,0,10,15,15,10,0,-30],
        [-40,-20,0,0,0,0,-20,-40], [-50,-40,-30,-30,-30,-30,-40,-50]
    ],
    'B': [
        [-20,-10,-10,-10,-10,-10,-10,-20], [-10,5,0,0,0,0,5,-10],
        [-10,10,10,10,10,10,10,-10], [-10,0,10,10,10,10,0,-10],
        [-10,5,5,10,10,5,5,-10], [-10,0,5,10,10,5,0,-10],
        [-10,0,0,0,0,0,0,-10], [-20,-10,-10,-10,-10,-10,-10,-20]
    ],
    'R': [
        [0,0,5,10,10,5,0,0], [-5,0,0,0,0,0,0,-5],
        [-5,0,0,0,0,0,0,-5], [-5,0,0,0,0,0,0,-5],
        [-5,0,0,0,0,0,0,-5], [-5,0,0,0,0,0,0,-5],
        [-5,0,0,0,0,0,0,-5], [0,0,5,10,10,5,0,0]
    ],
    'Q': [
        [-20,-10,-10,-5,-5,-10,-10,-20], [-10,0,0,0,0,0,0,-10],
        [-10,0,5,5,5,5,0,-10], [-5,0,5,5,5,5,0,-5],
        [0,0,5,5,5,5,0,-5], [-10,5,5,5,5,5,0,-10],
        [-10,0,5,0,0,0,0,-10], [-20,-10,-10,-5,-5,-10,-10,-20]
    ],
    'K': [
        [20,30,10,0,0,10,30,20], [20,0,0,0,0,0,0,20],
        [-10,0,0,0,0,0,0,-10], [-20,-10,0,0,0,0,-10,-20],
        [-30,-20,-10,0,0,-10,-20,-30], [-30,-40,-30,-20,-20,-30,-40,-30],
        [-40,-50,-40,-30,-30,-40,-50,-40], [-50,-60,-50,-40,-40,-50,-60,-50]
    ]
}

class ChessBot:
    def __init__(self):
        self.reset()

    def reset(self):
        # 8x8 board: uppercase=white, lowercase=black, '.'=empty
        self.board = [
            ['r','n','b','q','k','b','n','r'],
            ['p','p','p','p','p','p','p','p'],
            ['.', '.', '.', '.', '.', '.', '.', '.'],
            ['.', '.', '.', '.', '.', '.', '.', '.'],
            ['.', '.', '.', '.', '.', '.', '.', '.'],
            ['.', '.', '.', '.', '.', '.', '.', '.'],
            ['P','P','P','P','P','P','P','P'],
            ['R','N','B','Q','K','B','N','R']
        ]
        self.white_to_move = True
        self.castling = {'K': True, 'Q': True, 'k': True, 'q': True}
        self.en_passant = None  # target square
        self.halfmove = 0
        self.fullmove = 1

    def piece_color(self, p: str) -> str:
        if p == '.': return '.'
        return 'w' if p.isupper() else 'b'

    def copy_board(self):
        return [row[:] for row in self.board]

    def make_move(self, move: dict, real=True):
        """Apply move. real=True affects castling rights."""
        r1, c1, r2, c2 = move['r1'], move['c1'], move['r2'], move['c2']
        piece = self.board[r1][c1]
        captured = self.board[r2][c2]
        promo = move.get('promo', '')
        ep = move.get('ep', False)
        castle = move.get('castle', '')

        # Handle castling
        if castle:
            if castle == 'K':
                self.board[7][5] = 'R'
                self.board[7][7] = '.'
            elif castle == 'Q':
                self.board[7][3] = 'R'
                self.board[7][0] = '.'
            elif castle == 'k':
                self.board[0][5] = 'r'
                self.board[0][7] = '.'
            elif castle == 'q':
                self.board[0][3] = 'r'
                self.board[0][0] = '.'

        # Handle en passant capture
        if ep:
            cap_row = r1  # captured pawn is on same row as moving pawn
            self.board[cap_row][c2] = '.'

        # Move piece
        self.board[r2][c2] = piece
        self.board[r1][c1] = '.'

        # Handle promotion
        if promo:
            self.board[r2][c2] = promo

        # Update castling rights
        if real:
            if piece == 'K': self.castling['K'] = self.castling['Q'] = False
            if piece == 'k': self.castling['k'] = self.castling['q'] = False
            if piece == 'R':
                if r1 == 7 and c1 == 0: self.castling['Q'] = False
                if r1 == 7 and c1 == 7: self.castling['K'] = False
            if piece == 'r':
                if r1 == 0 and c1 == 0: self.castling['q'] = False
                if r1 == 0 and c1 == 7: self.castling['k'] = False

        # Update en passant square
        self.en_passant = None
        if piece.upper() == 'P' and abs(r2 - r1) == 2:
            self.en_passant = ((r1 + r2) // 2, c1)

        # Update counters
        if piece.upper() == 'P' or captured != '.':
            self.halfmove = 0
        else:
            self.halfmove += 1
        if not self.white_to_move:
            self.fullmove += 1

        self.white_to_move = not self.white_to_move

    def unmake_move(self, move: dict, saved_state: dict):
        """Undo move."""
        self.board = saved_state['board']
        self.white_to_move = saved_state['white']
        self.castling = saved_state['castling'].copy()
        self.en_passant = saved_state['ep_square']
        self.halfmove = saved_state['halfmove']
        self.fullmove = saved_state['fullmove']

    def save_state(self):
        return {
            'board': self.copy_board(),
            'white': self.white_to_move,
            'castling': self.castling.copy(),
            'ep_square': self.en_passant,
            'halfmove': self.halfmove,
            'fullmove': self.fullmove
        }

    def is_valid_square(self, r: int, c: int) -> bool:
        return 0 <= r < 8 and 0 <= c < 8

    def find_king(self, white: bool) -> Tuple[int, int]:
        king = 'K' if white else 'k'
        for r in range(8):
            for c in range(8):
                if self.board[r][c] == king:
                    return (r, c)
        return (-1, -1)

    def is_attacked(self, r: int, c: int, by_white: bool) -> bool:
        """Check if square (r,c) is attacked by given color."""
        # Check pawn attacks
        pawn = 'P' if by_white else 'p'
        pawn_dir = -1 if by_white else 1
        for dc in [-1, 1]:
            pr, pc = r + pawn_dir, c + dc
            if self.is_valid_square(pr, pc) and self.board[pr][pc] == pawn:
                return True

        # Check knight attacks
        knight = 'N' if by_white else 'n'
        for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            nr, nc = r + dr, c + dc
            if self.is_valid_square(nr, nc) and self.board[nr][nc] == knight:
                return True

        # Check king attacks
        king = 'K' if by_white else 'k'
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0: continue
                kr, kc = r + dr, c + dc
                if self.is_valid_square(kr, kc) and self.board[kr][kc] == king:
                    return True

        # Check sliding pieces (rook/queen for straights, bishop/queen for diagonals)
        rook = 'R' if by_white else 'r'
        queen = 'Q' if by_white else 'q'
        bishop = 'B' if by_white else 'b'

        # Straight lines (rook/queen)
        for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
            for dist in range(1, 8):
                nr, nc = r + dr * dist, c + dc * dist
                if not self.is_valid_square(nr, nc): break
                piece = self.board[nr][nc]
                if piece != '.':
                    if piece == rook or piece == queen:
                        return True
                    break

        # Diagonals (bishop/queen)
        for dr, dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            for dist in range(1, 8):
                nr, nc = r + dr * dist, c + dc * dist
                if not self.is_valid_square(nr, nc): break
                piece = self.board[nr][nc]
                if piece != '.':
                    if piece == bishop or piece == queen:
                        return True
                    break

        return False

    def in_check(self, white: bool) -> bool:
        kr, kc = self.find_king(white)
        return self.is_attacked(kr, kc, not white)

    def generate_moves(self, capture_only=False, check_legality=True) -> List[dict]:
        """Generate all legal moves for current side."""
        moves = []
        white = self.white_to_move

        for r1 in range(8):
            for c1 in range(8):
                piece = self.board[r1][c1]
                if piece == '.': continue
                if self.piece_color(piece) != ('w' if white else 'b'):
                    continue

                pt = piece.upper()

                # Generate pseudo-legal moves for each piece type
                if pt == 'P':
                    moves.extend(self._pawn_moves(r1, c1, white, capture_only))
                elif pt == 'N':
                    moves.extend(self._knight_moves(r1, c1, white, capture_only))
                elif pt == 'B':
                    moves.extend(self._bishop_moves(r1, c1, white, capture_only))
                elif pt == 'R':
                    moves.extend(self._rook_moves(r1, c1, white, capture_only))
                elif pt == 'Q':
                    moves.extend(self._queen_moves(r1, c1, white, capture_only))
                elif pt == 'K':
                    moves.extend(self._king_moves(r1, c1, white, capture_only))

        # Filter illegal moves (leaving king in check)
        if check_legality:
            legal = []
            for move in moves:
                saved = self.save_state()
                self.make_move(move, real=False)
                if not self.in_check(white):
                    legal.append(move)
                self.unmake_move(move, saved)
            moves = legal

        return moves

    def _pawn_moves(self, r: int, c: int, white: bool, capture_only: bool) -> List[dict]:
        moves = []
        direction = -1 if white else 1
        start_row = 6 if white else 1
        promo_row = 0 if white else 7

        # Forward move
        if not capture_only:
            nr = r + direction
            if self.is_valid_square(nr, c) and self.board[nr][c] == '.':
                if nr == promo_row:
                    for p in ['Q', 'R', 'B', 'N'] if white else ['q', 'r', 'b', 'n']:
                        moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': c, 'promo': p})
                else:
                    moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': c})
                    # Double push
                    if r == start_row:
                        nnr = r + 2 * direction
                        if self.board[nnr][c] == '.':
                            moves.append({'r1': r, 'c1': c, 'r2': nnr, 'c2': c})

        # Captures
        for dc in [-1, 1]:
            nr, nc = r + direction, c + dc
            if self.is_valid_square(nr, nc):
                target = self.board[nr][nc]
                if target != '.' and self.piece_color(target) != ('w' if white else 'b'):
                    if nr == promo_row:
                        for p in ['Q', 'R', 'B', 'N'] if white else ['q', 'r', 'b', 'n']:
                            moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc, 'promo': p})
                    else:
                        moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})
                # En passant
                elif self.en_passant == (nr, nc):
                    moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc, 'ep': True})

        return moves

    def _knight_moves(self, r: int, c: int, white: bool, capture_only: bool) -> List[dict]:
        moves = []
        for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            nr, nc = r + dr, c + dc
            if self.is_valid_square(nr, nc):
                target = self.board[nr][nc]
                if target == '.':
                    if not capture_only:
                        moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})
                elif self.piece_color(target) != ('w' if white else 'b'):
                    moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})
        return moves

    def _sliding_moves(self, r: int, c: int, white: bool, directions: List[Tuple[int,int]],
                       capture_only: bool, pt: str) -> List[dict]:
        moves = []
        for dr, dc in directions:
            for dist in range(1, 8):
                nr, nc = r + dr * dist, c + dc * dist
                if not self.is_valid_square(nr, nc): break
                target = self.board[nr][nc]
                if target == '.':
                    if not capture_only:
                        moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})
                else:
                    if self.piece_color(target) != ('w' if white else 'b'):
                        moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})
                    break
        return moves

    def _bishop_moves(self, r: int, c: int, white: bool, capture_only: bool) -> List[dict]:
        return self._sliding_moves(r, c, white, [(1,1),(1,-1),(-1,1),(-1,-1)], capture_only, 'B')

    def _rook_moves(self, r: int, c: int, white: bool, capture_only: bool) -> List[dict]:
        return self._sliding_moves(r, c, white, [(0,1),(0,-1),(1,0),(-1,0)], capture_only, 'R')

    def _queen_moves(self, r: int, c: int, white: bool, capture_only: bool) -> List[dict]:
        return self._sliding_moves(r, c, white, [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)], capture_only, 'Q')

    def _king_moves(self, r: int, c: int, white: bool, capture_only: bool) -> List[dict]:
        moves = []
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0: continue
                nr, nc = r + dr, c + dc
                if self.is_valid_square(nr, nc):
                    target = self.board[nr][nc]
                    if target == '.':
                        if not capture_only:
                            moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})
                    elif self.piece_color(target) != ('w' if white else 'b'):
                        moves.append({'r1': r, 'c1': c, 'r2': nr, 'c2': nc})

        # Castling
        if not capture_only and not self.in_check(white):
            if white:
                if self.castling['K'] and self.board[7][5] == '.' and self.board[7][6] == '.':
                    if not self.is_attacked(7, 5, False) and not self.is_attacked(7, 6, False):
                        moves.append({'r1': 7, 'c1': 6, 'r2': 7, 'c2': 4, 'castle': 'K'})
                if self.castling['Q'] and self.board[7][1] == '.' and self.board[7][2] == '.' and self.board[7][3] == '.':
                    if not self.is_attacked(7, 2, False) and not self.is_attacked(7, 3, False):
                        moves.append({'r1': 7, 'c1': 4, 'r2': 7, 'c2': 2, 'castle': 'Q'})
            else:
                if self.castling['k'] and self.board[0][5] == '.' and self.board[0][6] == '.':
                    if not self.is_attacked(0, 5, True) and not self.is_attacked(0, 6, True):
                        moves.append({'r1': 0, 'c1': 6, 'r2': 0, 'c2': 4, 'castle': 'k'})
                if self.castling['q'] and self.board[0][1] == '.' and self.board[0][2] == '.' and self.board[0][3] == '.':
                    if not self.is_attacked(0, 2, True) and not self.is_attacked(0, 3, True):
                        moves.append({'r1': 0, 'c1': 4, 'r2': 0, 'c2': 2, 'castle': 'q'})

        return moves

    def evaluate(self) -> int:
        """Position evaluation. Positive = white advantage."""
        score = 0
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p == '.': continue

                pt = p.upper()
                is_white = p.isupper()
                sign = 1 if is_white else -1

                # Material
                score += sign * PIECE_VAL[pt]

                # Piece-square table
                pst_r = r if is_white else 7 - r
                score += sign * PST[pt][pst_r][c]

        # Mobility bonus
        white_moves = len(self.generate_moves())
        self.white_to_move = not self.white_to_move
        black_moves = len(self.generate_moves())
        self.white_to_move = not self.white_to_move
        score += 10 * (white_moves - black_moves)

        return score

    def minimax(self, depth: int, alpha: int, beta: int, maximizing: bool) -> Tuple[int, Optional[dict]]:
        if depth == 0:
            return self.quiescence(alpha, beta, maximizing), None

        moves = self.generate_moves()
        if not moves:
            if self.in_check(self.white_to_move):
                return (-100000, None) if maximizing else (100000, None)  # Checkmate
            return (0, None)  # Stalemate

        # Move ordering: captures first
        moves.sort(key=lambda m: (self.board[m['r2']][m['c2']] != '.', m.get('ep', False)))

        best_move = moves[0]

        if maximizing:
            max_eval = float('-inf')
            for move in moves:
                saved = self.save_state()
                self.make_move(move)
                eval_score, _ = self.minimax(depth - 1, alpha, beta, False)
                self.unmake_move(move, saved)
                if eval_score > max_eval:
                    max_eval = eval_score
                    best_move = move
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
            return (max_eval, best_move)
        else:
            min_eval = float('inf')
            for move in moves:
                saved = self.save_state()
                self.make_move(move)
                eval_score, _ = self.minimax(depth - 1, alpha, beta, True)
                self.unmake_move(move, saved)
                if eval_score < min_eval:
                    min_eval = eval_score
                    best_move = move
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break
            return (min_eval, best_move)

    def quiescence(self, alpha: int, beta: int, maximizing: bool) -> int:
        stand_pat = self.evaluate()
        if maximizing:
            if stand_pat >= beta:
                return beta
            alpha = max(alpha, stand_pat)
        else:
            if stand_pat <= alpha:
                return alpha
            beta = min(beta, stand_pat)

        moves = self.generate_moves(capture_only=True)

        if maximizing:
            for move in moves:
                saved = self.save_state()
                self.make_move(move)
                score = self.quiescence(alpha, beta, False)
                self.unmake_move(move, saved)
                if score >= beta:
                    return beta
                alpha = max(alpha, score)
            return alpha
        else:
            for move in moves:
                saved = self.save_state()
                self.make_move(move)
                score = self.quiescence(alpha, beta, True)
                self.unmake_move(move, saved)
                if score <= alpha:
                    return alpha
                beta = min(beta, score)
            return beta

    def get_best_move(self, depth: int = 3) -> dict:
        """Get best move using iterative deepening."""
        best = None
        for d in range(1, depth + 1):
            _, move = self.minimax(d, float('-inf'), float('inf'), self.white_to_move)
            if move:
                best = move
        return best if best else (self.generate_moves() or [{}])[0]

    def print_board(self):
        print("\n  a b c d e f g h")
        print("  ----------------")
        for r in range(8):
            row = f"{8-r}|"
            for c in range(8):
                p = self.board[r][c]
                row += ('.' if p == '.' else p) + ' '
            print(row + f"|{8-r}")
        print("  ----------------")
        print("  a b c d e f g h\n")

    def parse_move(self, text: str) -> Optional[dict]:
        """Parse algebraic move like 'e2e4' or 'e2-e4'."""
        text = text.strip().replace('-', '')
        if len(text) < 4:
            return None
        try:
            c1 = ord(text[0]) - ord('a')
            r1 = 8 - int(text[1])
            c2 = ord(text[2]) - ord('a')
            r2 = 8 - int(text[3])
            promo = text[4].upper() if len(text) > 4 else ''

            # Find matching legal move
            for move in self.generate_moves():
                if move['r1'] == r1 and move['c1'] == c1 and move['r2'] == r2 and move['c2'] == c2:
                    if promo:
                        if move.get('promo', '').upper() == promo:
                            return move
                    else:
                        return move
        except:
            pass
        return None

    def is_checkmate(self) -> bool:
        return not self.generate_moves() and self.in_check(self.white_to_move)

    def is_stalemate(self) -> bool:
        return not self.generate_moves() and not self.in_check(self.white_to_move)


class ChessGUI:
    """Graphical interface for playing chess against the bot."""

    def __init__(self, root, bot: ChessBot):
        self.root = root
        self.bot = bot
        self.root.title("Chess Bot (~1200 ELO)")
        self.root.resizable(False, False)

        self.square_size = 60
        self.selected = None
        self.preview_sq = None  # For right-click preview
        self.play_black = False
        self.game_over = False
        self.bot_thinking = False

        # Colors
        self.light_sq = "#F0D9B5"
        self.dark_sq = "#B58863"
        self.highlight = "#FFFACD"
        self.valid_move = "#7B61FF"
        self.preview_color = "#FFD700"  # Gold for preview
        self.arrow_color = "#00FF00"  # Green for arrows

        # Create board frame
        self.board_frame = tk.Frame(root)
        self.board_frame.pack(padx=10, pady=10)

        # Canvas for board
        self.canvas = tk.Canvas(
            self.board_frame,
            width=8 * self.square_size,
            height=8 * self.square_size
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Button-3>", self.on_right_click)  # Right-click for preview

        # Status label
        self.status = tk.Label(root, text="Your turn (White)", font=("Arial", 12))
        self.status.pack(pady=5)

        # Buttons
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="New Game", command=self.new_game).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Play Black", command=self.flip_color).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Quit", command=root.quit).pack(side=tk.LEFT, padx=5)

        # Piece symbols (Unicode)
        self.pieces = {
            'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
            'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'
        }

        self.draw_board()

        # If player chose black, bot moves first
        if self.play_black:
            self.root.after(500, self.bot_move)

    def draw_board(self):
        """Draw the chess board and pieces."""
        self.canvas.delete("all")

        # Draw squares
        for r in range(8):
            for c in range(8):
                color = self.light_sq if (r + c) % 2 == 0 else self.dark_sq
                if self.selected and self.selected[0] == r and self.selected[1] == c:
                    color = self.highlight
                x1, y1 = c * self.square_size, r * self.square_size
                x2, y2 = x1 + self.square_size, y1 + self.square_size
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")

    def _draw_arrow(self, r1, c1, r2, c2):
        """Draw an arrow from (r1,c1) to (r2,c2)."""
        x1 = c1 * self.square_size + self.square_size // 2
        y1 = r1 * self.square_size + self.square_size // 2
        x2 = c2 * self.square_size + self.square_size // 2
        y2 = r2 * self.square_size + self.square_size // 2

        # Calculate arrow angle
        import math
        angle = math.atan2(y2 - y1, x2 - x1)
        arrow_len = 15
        arrow_angle = math.radians(30)

        # Arrow head points
        ax1 = x2 - arrow_len * math.cos(angle - arrow_angle)
        ay1 = y2 - arrow_len * math.sin(angle - arrow_angle)
        ax2 = x2 - arrow_len * math.cos(angle + arrow_angle)
        ay2 = y2 - arrow_len * math.sin(angle + arrow_angle)

        # Draw arrow line and head
        self.canvas.create_line(x1, y1, x2, y2, fill=self.arrow_color, width=3, arrow=tk.LAST)
        self.canvas.create_polygon(x2, y2, ax1, ay1, ax2, ay2, fill=self.arrow_color)

        # Highlight valid moves (dots for left-click selection)
        if self.selected:
            moves = self.bot.generate_moves()
            for move in moves:
                if move['r1'] == self.selected[0] and move['c1'] == self.selected[1]:
                    r, c = move['r2'], move['c2']
                    x = c * self.square_size + self.square_size // 2
                    y = r * self.square_size + self.square_size // 2
                    self.canvas.create_oval(
                        x - 10, y - 10, x + 10, y + 10,
                        fill=self.valid_move, stipple="gray50"
                    )

        # Preview arrows for right-click
        if self.preview_sq:
            pr, pc = self.preview_sq
            # Highlight the preview square
            x1, y1 = pc * self.square_size, pr * self.square_size
            x2, y2 = x1 + self.square_size, y1 + self.square_size
            self.canvas.create_rectangle(x1, y1, x2, y2,
                outline=self.preview_color, width=3)
            # Draw arrows to all valid move targets
            moves = self.bot.generate_moves()
            for move in moves:
                if move['r1'] == pr and move['c1'] == pc:
                    self._draw_arrow(pr, pc, move['r2'], move['c2'])

        # Draw pieces
        for r in range(8):
            for c in range(8):
                piece = self.bot.board[r][c]
                if piece != '.':
                    x = c * self.square_size + self.square_size // 2
                    y = r * self.square_size + self.square_size // 2
                    self.canvas.create_text(
                        x, y, text=self.pieces[piece],
                        font=("Arial", 36), fill="black"
                    )

    def on_click(self, event):
        """Handle left-click (select and move)."""
        if self.game_over or self.bot_thinking or (self.bot.white_to_move == self.play_black):
            return

        # Clear preview on left click
        self.preview_sq = None

        c = event.x // self.square_size
        r = event.y // self.square_size

        if not (0 <= r < 8 and 0 <= c < 8):
            return

        # If clicking on a valid move target, make the move
        if self.selected:
            move = self.get_move(self.selected, (r, c))
            if move:
                # Handle promotion dialog
                if move.get('promo'):
                    promo = self.ask_promotion()
                    if promo:
                        move['promo'] = promo
                        self.bot.make_move(move)
                        self.draw_board()
                        self.selected = None
                        self.root.after(500, self.bot_move)
                    return
                self.bot.make_move(move)
                self.draw_board()
                self.selected = None
                self.root.after(500, self.bot_move)
                return

        # Select piece
        piece = self.bot.board[r][c]
        if piece != '.' and self.bot.piece_color(piece) == 'w':
            self.selected = (r, c)
            self.draw_board()
        else:
            self.selected = None
            self.draw_board()

    def on_right_click(self, event):
        """Handle right-click (preview moves with arrows)."""
        if self.game_over or self.bot_thinking:
            return

        c = event.x // self.square_size
        r = event.y // self.square_size

        if not (0 <= r < 8 and 0 <= c < 8):
            return

        piece = self.bot.board[r][c]

        # Only show preview for own pieces
        if piece != '.' and self.bot.piece_color(piece) == 'w':
            self.preview_sq = (r, c)
            self.draw_board()
        else:
            self.preview_sq = None
            self.draw_board()

    def get_move(self, from_sq: Tuple[int,int], to_sq: Tuple[int,int]) -> Optional[dict]:
        """Find legal move matching squares."""
        r1, c1 = from_sq
        r2, c2 = to_sq
        for move in self.bot.generate_moves():
            if move['r1'] == r1 and move['c1'] == c1 and move['r2'] == r2 and move['c2'] == c2:
                return move
        return None

    def ask_promotion(self) -> str:
        """Show promotion choice dialog."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Promotion")
        dialog.transient(self.root)
        dialog.grab_set()

        result = ['Q']  # Default to queen

        def select(piece):
            result[0] = piece
            dialog.destroy()

        tk.Label(dialog, text="Choose promotion:").pack(pady=10)
        frame = tk.Frame(dialog)
        frame.pack(pady=5)
        for p in ['Q', 'R', 'B', 'N']:
            tk.Button(frame, text=self.pieces[p], width=3, height=2,
                     font=("Arial", 24), command=lambda x=p: select(x)).pack(side=tk.LEFT, padx=5)

        self.root.wait_window(dialog)
        return result[0] if self.bot.white_to_move else result[0].lower()

    def bot_move(self):
        """Bot makes a move (runs in background thread)."""
        if self.game_over:
            return

        # Disable interactions during bot turn
        self.bot_thinking = True

        def think():
            try:
                # Check for game end
                if self.bot.is_checkmate():
                    self.root.after(0, self._end_game, "Checkmate! You win!")
                    return
                if self.bot.is_stalemate():
                    self.root.after(0, self._end_game, "Stalemate!")
                    return

                # Get best move
                move = self.bot.get_best_move(depth=3)

                if move:
                    self.bot.make_move(move)
                    move_info = (move, self.bot.is_checkmate(), self.bot.is_stalemate())
                    self.root.after(0, self._apply_bot_move, move_info)
                else:
                    self.root.after(0, self._end_game, "No legal moves!")

            except Exception as e:
                self.root.after(0, self._handle_error, str(e))

        # Start thinking in background
        thread = threading.Thread(target=think, daemon=True)
        thread.start()

    def _apply_bot_move(self, move_info):
        """Apply bot's move on main thread."""
        move, is_mate, is_stale = move_info
        self.draw_board()

        if is_mate:
            self._end_game("Checkmate! Bot wins!")
        elif is_stale:
            self._end_game("Stalemate!")
        else:
            self.bot_thinking = False
            self.status.config(text="Your turn (White)" if not self.play_black else "Your turn (Black)")

    def _end_game(self, message):
        """Handle game end."""
        self.game_over = True
        self.status.config(text=message)
        messagebox.showinfo("Game Over", message)

    def _handle_error(self, error):
        """Handle errors."""
        self.bot_thinking = False
        messagebox.showerror("Error", f"An error occurred: {error}")

    def new_game(self):
        """Start new game."""
        self.bot.reset()
        self.selected = None
        self.game_over = False
        self.bot_thinking = False
        self.draw_board()
        self.status.config(text="Your turn (White)")
        if self.play_black:
            self.root.after(500, self.bot_move)

    def flip_color(self):
        """Switch to play black."""
        self.play_black = not self.play_black
        self.new_game()


def main():
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        # CLI mode
        bot = ChessBot()
        print("=== Chess Bot (~1200 ELO) ===")
        print("Enter moves like: e2e4, e7e8q (promotion)")
        print("Type 'quit' to exit, 'flip' to play black\n")

        play_black = False

        while True:
            bot.print_board()

            if bot.is_checkmate():
                print(f"Checkmate! {'Black' if bot.white_to_move else 'White'} wins!")
                break
            if bot.is_stalemate():
                print("Stalemate!")
                break

            if bot.white_to_move == play_black:
                print("Bot thinking...")
                move = bot.get_best_move(depth=3)
                if move:
                    bot.make_move(move)
                    files = 'abcdefgh'
                    promo = move.get('promo', '')
                    print(f"Bot plays: {files[move['c1']]}{8-move['r1']}{files[move['c2']]}{8-move['r2']}{promo.lower() if promo else ''}")
            else:
                user = input("Your move: ").strip()
                if user.lower() == 'quit':
                    break
                if user.lower() == 'flip':
                    play_black = not play_black
                    continue
                move = bot.parse_move(user)
                if move:
                    bot.make_move(move)
                else:
                    print("Invalid move. Try again (e.g., e2e4)")
                    continue

        bot.print_board()
    else:
        # GUI mode (default)
        root = tk.Tk()
        bot = ChessBot()
        gui = ChessGUI(root, bot)
        root.mainloop()


if __name__ == "__main__":
    main()
