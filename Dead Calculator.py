#!/usr/bin/env python3
"""
Dead Calculator
A black-themed calculator GUI with big pressable buttons.
Uses Python's decimal module with high precision so it handles
extremely large and extremely small numbers without breaking.
"""

import tkinter as tk
from decimal import Decimal, InvalidOperation, getcontext, DivisionByZero
import re

# High precision so huge / tiny numbers don't lose accuracy or overflow
getcontext().prec = 100

# Only these characters are ever allowed in the expression.
# This keeps evaluation safe (no arbitrary code execution).
ALLOWED_CHARS = re.compile(r'^[0-9\.\+\-\*/\(\)% ]*$')


class DeadCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Dead Calculator")
        self.root.configure(bg="black")
        self.root.resizable(False, False)

        self.expression = ""
        self.just_evaluated = False

        # Title label
        title = tk.Label(
            root,
            text="Dead Calculator",
            bg="black",
            fg="#39FF14",  # neon green, readable on black
            font=("Consolas", 22, "bold"),
            pady=10,
        )
        title.grid(row=0, column=0, columnspan=4, sticky="nsew")

        # Display
        self.display_var = tk.StringVar(value="0")
        display = tk.Entry(
            root,
            textvariable=self.display_var,
            font=("Consolas", 26),
            bg="black",
            fg="white",
            insertbackground="white",
            justify="right",
            bd=0,
            relief="flat",
            state="readonly",
            readonlybackground="black",
        )
        display.grid(row=1, column=0, columnspan=4, sticky="nsew", padx=10, pady=(0, 10), ipady=20)

        # Button layout
        buttons = [
            ("C", 2, 0), ("(", 2, 1), (")", 2, 2), ("/", 2, 3),
            ("7", 3, 0), ("8", 3, 1), ("9", 3, 2), ("*", 3, 3),
            ("4", 4, 0), ("5", 4, 1), ("6", 4, 2), ("-", 4, 3),
            ("1", 5, 0), ("2", 5, 1), ("3", 5, 2), ("+", 5, 3),
            ("0", 6, 0), (".", 6, 1), ("⌫", 6, 2), ("=", 6, 3),
        ]

        for (text, row, col) in buttons:
            self._make_button(text, row, col)

        for i in range(4):
            root.grid_columnconfigure(i, weight=1)
        for i in range(7):
            root.grid_rowconfigure(i, weight=1)

    def _make_button(self, text, row, col):
        if text == "=":
            bg, fg, active = "#39FF14", "black", "#2ecc11"
        elif text in ("C", "⌫"):
            bg, fg, active = "#ff3b30", "white", "#cc2f26"
        elif text in ("/", "*", "-", "+", "(", ")"):
            bg, fg, active = "#333333", "#39FF14", "#4a4a4a"
        else:
            bg, fg, active = "#1a1a1a", "white", "#333333"

        btn = tk.Button(
            self.root,
            text=text,
            font=("Consolas", 20, "bold"),
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=fg,
            bd=0,
            relief="flat",
            command=lambda t=text: self.on_button(t),
        )
        btn.grid(row=row, column=col, sticky="nsew", padx=4, pady=4, ipadx=10, ipady=18)

    def on_button(self, char):
        if char == "C":
            self.expression = ""
            self.display_var.set("0")
            self.just_evaluated = False
            return

        if char == "⌫":
            self.expression = self.expression[:-1]
            self.display_var.set(self.expression if self.expression else "0")
            self.just_evaluated = False
            return

        if char == "=":
            self.evaluate()
            return

        # If we just evaluated and user starts typing a number, start fresh
        if self.just_evaluated and char not in ("+", "-", "*", "/"):
            self.expression = ""
        self.just_evaluated = False

        self.expression += char
        self.display_var.set(self.expression)

    def evaluate(self):
        expr = self.expression.strip()
        if not expr:
            return

        if not ALLOWED_CHARS.match(expr):
            self.display_var.set("Error")
            self.expression = ""
            return

        try:
            result = self._safe_eval(expr)
            result = self._format_result(result)
            self.display_var.set(result)
            self.expression = result
            self.just_evaluated = True
        except (DivisionByZero, ZeroDivisionError):
            self.display_var.set("Cannot divide by 0")
            self.expression = ""
            self.just_evaluated = True
        except (InvalidOperation, ValueError, SyntaxError, OverflowError):
            self.display_var.set("Error")
            self.expression = ""
            self.just_evaluated = True
        except Exception:
            self.display_var.set("Error")
            self.expression = ""
            self.just_evaluated = True

    def _safe_eval(self, expr):
        """
        Tokenize and evaluate the expression using Decimal for
        arbitrary precision, without using eval() on raw strings.
        Supports + - * / ( ) and unary minus.
        """
        tokens = self._tokenize(expr)
        pos = [0]

        def peek():
            return tokens[pos[0]] if pos[0] < len(tokens) else None

        def advance():
            tok = tokens[pos[0]]
            pos[0] += 1
            return tok

        def parse_expression():
            value = parse_term()
            while peek() in ("+", "-"):
                op = advance()
                rhs = parse_term()
                value = value + rhs if op == "+" else value - rhs
            return value

        def parse_term():
            value = parse_factor()
            while peek() in ("*", "/"):
                op = advance()
                rhs = parse_factor()
                if op == "*":
                    value = value * rhs
                else:
                    if rhs == 0:
                        raise ZeroDivisionError()
                    value = value / rhs
            return value

        def parse_factor():
            tok = peek()
            if tok == "-":
                advance()
                return -parse_factor()
            if tok == "+":
                advance()
                return parse_factor()
            if tok == "(":
                advance()
                value = parse_expression()
                if peek() != ")":
                    raise SyntaxError("Missing closing parenthesis")
                advance()
                return value
            if tok is None:
                raise SyntaxError("Unexpected end of expression")
            # number token
            advance()
            return Decimal(tok)

        if not tokens:
            raise SyntaxError("Empty expression")

        result = parse_expression()
        if pos[0] != len(tokens):
            raise SyntaxError("Unexpected trailing input")
        return result

    def _tokenize(self, expr):
        expr = expr.replace(" ", "")
        tokens = []
        i = 0
        n = len(expr)
        while i < n:
            c = expr[i]
            if c in "+-*/()":
                tokens.append(c)
                i += 1
            elif c.isdigit() or c == ".":
                j = i
                dot_seen = False
                while j < n and (expr[j].isdigit() or expr[j] == "."):
                    if expr[j] == ".":
                        if dot_seen:
                            raise SyntaxError("Malformed number")
                        dot_seen = True
                    j += 1
                num_str = expr[i:j]
                if num_str == ".":
                    raise SyntaxError("Malformed number")
                tokens.append(num_str)
                i = j
            else:
                raise SyntaxError(f"Unexpected character: {c}")
        return tokens

    def _format_result(self, value: Decimal) -> str:
        # Normalize to strip trailing zeros, but keep integers clean
        value = value.normalize()
        # Avoid scientific notation for reasonably sized numbers,
        # but allow it for truly huge/tiny ones so the display stays sane.
        text = format(value, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        if text in ("", "-"):
            text = "0"
        return text


if __name__ == "__main__":
    root = tk.Tk()
    app = DeadCalculator(root)
    root.mainloop()