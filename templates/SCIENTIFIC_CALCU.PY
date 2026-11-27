import tkinter as tk
import math


# ---------------- Matrix support ----------------
class Matrix:
    def __init__(s, rows):
        s.a = [[float(x) for x in r] for r in rows]
        if not s.a or any(len(r) != len(s.a[0]) for r in s.a):
            raise ValueError("bad matrix")

    shape = property(lambda s: (len(s.a), len(s.a[0])))

    def _op(s, o, f):
        if not isinstance(o, Matrix) or o.shape != s.shape:
            raise ValueError("shape")
        return Matrix([[f(x, y) for x, y in zip(r, q)] for r, q in zip(s.a, o.a)])

    def __add__(s, o): return s._op(o, lambda x, y: x + y)
    def __sub__(s, o): return s._op(o, lambda x, y: x - y)
    def __neg__(s): return s * -1
    def __truediv__(s, k): return s * (1 / k)

    def __mul__(s, o):
        if isinstance(o, Matrix):
            if s.shape[1] != o.shape[0]:
                raise ValueError("shape")
            return Matrix([[sum(x * y for x, y in zip(r, c)) for c in zip(*o.a)]
                           for r in s.a])
        return Matrix([[x * o for x in r] for r in s.a])

    __rmul__ = __mul__

    def __pow__(s, n):
        if n < 0:
            return inv(s) ** -n
        r = I(s.shape[0])
        for _ in range(int(n)):
            r = r * s
        return r

    def __repr__(s):
        g = lambda v: int(v) if round(v, 10) == int(round(v, 10)) else round(v, 10)
        return "M(" + str([[g(v) for v in r] for r in s.a]).replace(" ", "") + ")"


def _eliminate(m, aug=None):
    """Gauss-Jordan on a copy; returns (rows, det, rank)."""
    a = [r[:] + (aug[i][:] if aug else []) for i, r in enumerate(m.a)]
    n, cols, d, rank = len(a), len(m.a[0]), 1.0, 0
    for c in range(cols):
        p = max(range(rank, n), key=lambda i: abs(a[i][c]), default=None)
        if p is None or abs(a[p][c]) < 1e-12:
            d = 0.0
            continue
        if p != rank:
            a[p], a[rank] = a[rank], a[p]
            d = -d
        d *= a[rank][c]
        a[rank] = [x / a[rank][c] for x in a[rank]]
        for i in range(n):
            if i != rank:
                f = a[i][c]
                a[i] = [x - f * y for x, y in zip(a[i], a[rank])]
        rank += 1
        if rank == n:
            break
    return a, d, rank


def _square(m):
    if m.shape[0] != m.shape[1]:
        raise ValueError("not square")


def det(m):
    _square(m)
    return round(_eliminate(m)[1], 10)


def inv(m):
    _square(m)
    n = m.shape[0]
    a, _, rank = _eliminate(m, [[float(i == j) for j in range(n)] for i in range(n)])
    if rank < n:
        raise ValueError("singular")
    return Matrix([r[n:] for r in a])


def rank(m): return _eliminate(m)[2]
def T(m): return Matrix(list(zip(*m.a)))
def tr(m): _square(m); return sum(m.a[i][i] for i in range(m.shape[0]))
def I(n): return Matrix([[float(i == j) for j in range(int(n))] for i in range(int(n))])


# ---------------- GUI ----------------
root = tk.Tk()
root.title("Scientific Calculator")
root.geometry("440x780")
root.configure(bg="#252525")
root.resizable(False, False)

expr, ans = "", "0"

display = tk.Entry(root, font=("Consolas", 20), justify="right", bg="#c5d0b5",
                   fg="#202820", bd=8, relief="sunken", width=26)
display.pack(padx=18, pady=20, ipady=15)
display.insert(0, "0")

rad = math.radians
env = {"sqrt": math.sqrt, "log": math.log10, "ln": math.log, "pi": math.pi,
       "e": math.e, "factorial": math.factorial,
       "sin": lambda x: math.sin(rad(x)), "cos": lambda x: math.cos(rad(x)),
       "tan": lambda x: math.tan(rad(x)),
       "M": Matrix, "det": det, "inv": inv, "T": T, "tr": tr, "I": I, "rank": rank}

buttons = [
    ["SHIFT", "ALPHA", "MODE", "DEL", "AC"],
    ["mat", "row", "end", ",", "det"],
    ["inv", "T", "tr", "I", "rank"],
    ["sin", "cos", "tan", "log", "ln"],
    ["x²", "x³", "√", "^", "1/x"],
    ["(", ")", "pi", "e", "Ans"],
    ["7", "8", "9", "÷", "×"],
    ["4", "5", "6", "+", "-"],
    ["1", "2", "3", ".", "="],
    ["0", "00", "EXP", "!", "OFF"],
]
MATRIX_KEYS = {"mat", "row", "end", ",", "det", "inv", "T", "tr", "I", "rank"}

# Text inserted for special keys
insert = {"x²": "**2", "x³": "**3", "√": "sqrt(", "1/x": "1/(", "EXP": "*10**",
          "!": "factorial(", "^": "**", "×": "*", "÷": "/",
          "mat": "M([[", "row": "],[", "end": "]])",
          **{f: f + "(" for f in ("sin", "cos", "tan", "log", "ln",
                                  "det", "inv", "T", "tr", "I", "rank")}}


def press(key):
    global expr, ans
    if key == "OFF":
        return root.destroy()
    if key in ("SHIFT", "ALPHA", "MODE"):
        return
    if key == "AC":
        expr = ""
    elif key == "DEL":
        expr = expr[:-1]
    elif key == "=":
        try:
            r = eval(expr, {"__builtins__": None}, env)
            ans = repr(r) if isinstance(r, Matrix) else str(round(r, 10))
            expr = ans
        except Exception:
            expr = "Error"
    else:
        if expr == "Error":
            expr = ""
        expr += ans if key == "Ans" else insert.get(key, key)
    display.delete(0, tk.END)
    display.insert(0, expr or "0")


def color(key):
    if key in ("DEL", "AC", "OFF"):
        return "#c87932", "white"
    if key in MATRIX_KEYS:
        return "#2f6f6a", "white"
    if key in ("sin", "cos", "tan", "log", "ln", "x²", "x³", "√", "^", "1/x",
               "!", "SHIFT", "ALPHA", "MODE"):
        return "#444b55", "white"
    if key == "=":
        return "#d99a36", "#171717"
    return "#dedede", "#161616"


frame = tk.Frame(root, bg="#252525")
frame.pack(padx=12, fill="both", expand=True)

for r, row in enumerate(buttons):
    for c, key in enumerate(row):
        bg, fg = color(key)
        tk.Button(frame, text=key, font=("Arial", 11, "bold"), bg=bg, fg=fg,
                  activebackground="#999999", bd=3, command=lambda k=key: press(k)
                  ).grid(row=r, column=c, padx=4, pady=5, sticky="nsew", ipady=6)

for i in range(5):
    frame.columnconfigure(i, weight=1)
for i in range(len(buttons)):
    frame.rowconfigure(i, weight=1)

root.mainloop()
