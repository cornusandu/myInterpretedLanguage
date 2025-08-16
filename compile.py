# ast_calc.py
from dataclasses import dataclass
from rply import LexerGenerator, ParserGenerator

# ---------- AST nodes ----------
@dataclass
class Number:
    value: int
    pos: tuple | None = None  # (line, col)

@dataclass
class Ident:
    name: str
    pos: tuple | None = None

@dataclass
class BinOp:
    op: str
    left: "Expr"
    right: "Expr"
    pos: tuple | None = None

@dataclass
class Assign:
    name: str
    expr: "Expr"
    pos: tuple | None = None

Expr = Number | Ident | BinOp | Assign

# ---------- Lexer ----------
def build_lexer():
    lg = LexerGenerator()
    lg.add("NUMBER",  r"\d+")
    lg.add("IDENT",   r"[A-Za-z_]\w*")
    lg.add("PLUS",    r"\+")
    lg.add("MINUS",   r"-")
    lg.add("TIMES",   r"\*")
    lg.add("DIV",     r"/")
    lg.add("ASSIGN",  r"=")
    lg.add("LPAREN",  r"\(")
    lg.add("RPAREN",  r"\)")
    lg.add("SEMI",    r";")
    lg.ignore(r"[ \t]+")
    lg.ignore(r"#[^\n]*")  # comments
    return lg.build()

# ---------- Parser (with precedence) ----------
# Precedence: lowest -> highest
pg = ParserGenerator(
    ["NUMBER","IDENT","PLUS","MINUS","TIMES","DIV","ASSIGN","LPAREN","RPAREN","SEMI"],
    precedence=[
        ("left", ["PLUS", "MINUS"]),
        ("left", ["TIMES", "DIV"]),
        ("right", ["ASSIGN"]),  # right-associative: a = b = 3
        ("right", ["UMINUS"]),  # unary minus
    ],
)

def _pos(tok):
    if tok is None:
        return None
    sp = tok.getsourcepos()
    # rply uses absolute index; line/col are tracked internally if you feed newlines.
    # For simplicity we just return (idx,) here; extend as needed.
    return (sp.idx,)

@pg.production("program : statements")
def program_p(p):
    # Return list of statements (each statement is an Expr, often Assign or Expr)
    return p[0]

@pg.production("statements : statements statement")
def statements_more(p):
    return p[0] + [p[1]]

@pg.production("statements : statement")
def statements_single(p):
    return [p[0]]

@pg.production("statement : expr SEMI")
def statement_expr(p):
    return p[0]

# Assignment has the lowest (explicit) precedence (handled by the precedence table)
@pg.production("expr : IDENT ASSIGN expr")
def expr_assign(p):
    name_tok, _, expr_node = p
    return Assign(name_tok.value, expr_node, pos=_pos(name_tok))

# Binary ops
@pg.production("expr : expr PLUS expr")
@pg.production("expr : expr MINUS expr")
@pg.production("expr : expr TIMES expr")
@pg.production("expr : expr DIV expr")
def expr_binop(p):
    left, op_tok, right = p
    return BinOp(op_tok.name, left, right, pos=_pos(op_tok))

# Unary minus (use precedence label UMINUS)
@pg.production("expr : MINUS expr")
#@pg.precedence("UMINUS")
def expr_uminus(p):
    op_tok, expr_node = p
    return BinOp("UMINUS", Number(0, pos=_pos(op_tok)), expr_node, pos=_pos(op_tok))

# Grouping
@pg.production("expr : LPAREN expr RPAREN")
def expr_paren(p):
    return p[1]

# Atoms
@pg.production("expr : NUMBER")
def expr_number(p):
    tok = p[0]
    return Number(int(tok.value), pos=_pos(tok))

@pg.production("expr : IDENT")
def expr_ident(p):
    tok = p[0]
    return Ident(tok.value, pos=_pos(tok))

@pg.error
def error_handler(token):
    raise SyntaxError(f"Unexpected token {token} at index {token.getsourcepos().idx}")

parser = pg.build()
lexer = build_lexer()

# ---------- Demo ----------
if __name__ == "__main__":
    code = """
        x = 3 + 4 * 2;
        y = (x - 5) / 3;
        z = -y + x * 10;
        x;  # expression as a statement is allowed too
    """
    tokens = lexer.lex(code)
    ast = parser.parse(tokens)
    from pprint import pprint
    pprint(ast)  # list[Expr] -> your AST
