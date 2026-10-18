"""Expression evaluator for the invoicing sandbox."""

_DIGITS = frozenset("0123456789")
_SYMBOLS = frozenset("+-*/()")


def _tokenize(expression):
    """Return a list of ``(kind, value)`` tokens for *expression*.

    Numbers are tokenized as ``("number", int)``; every other token uses the
    character itself as both kind and value.  Whitespace is skipped.  Raises
    ``ValueError`` for any character that is not a digit, operator,
    parenthesis or whitespace.
    """
    tokens = []
    i = 0
    length = len(expression)
    while i < length:
        ch = expression[i]
        if ch.isspace():
            i += 1
        elif ch in _DIGITS:
            start = i
            i += 1
            while i < length and expression[i] in _DIGITS:
                i += 1
            tokens.append(("number", int(expression[start:i])))
        elif ch in _SYMBOLS:
            tokens.append((ch, ch))
            i += 1
        else:
            raise ValueError("unknown token %r in expression" % ch)
    return tokens


class _Parser:
    """Recursive-descent parser that evaluates while it parses.

    Grammar::

        expression := term (('+' | '-') term)*
        term       := factor (('*' | '/') factor)*
        factor     := ('+' | '-') factor | primary
        primary    := NUMBER | '(' expression ')'
    """

    def __init__(self, tokens):
        self._tokens = tokens
        self._pos = 0

    def parse(self):
        if not self._tokens:
            raise ValueError("empty expression")
        value = self._expression()
        if self._pos != len(self._tokens):
            raise ValueError(
                "unexpected token %r" % (self._tokens[self._pos][0],)
            )
        return value

    def _peek(self):
        if self._pos < len(self._tokens):
            return self._tokens[self._pos][0]
        return None

    def _next(self):
        token = self._tokens[self._pos]
        self._pos += 1
        return token

    def _expression(self):
        value = self._term()
        while self._peek() in ("+", "-"):
            operator = self._next()[0]
            right = self._term()
            if operator == "+":
                value = value + right
            else:
                value = value - right
        return value

    def _term(self):
        value = self._factor()
        while self._peek() in ("*", "/"):
            operator = self._next()[0]
            right = self._factor()
            if operator == "*":
                value = value * right
            else:
                if right == 0:
                    raise ZeroDivisionError("division by zero")
                value = value // right
        return value

    def _factor(self):
        kind = self._peek()
        if kind == "-":
            self._next()
            return -self._factor()
        if kind == "+":
            self._next()
            return self._factor()
        return self._primary()

    def _primary(self):
        kind = self._peek()
        if kind == "number":
            return self._next()[1]
        if kind == "(":
            self._next()
            value = self._expression()
            if self._peek() != ")":
                raise ValueError("expected ')'")
            self._next()
            return value
        raise ValueError("expected a number or '('")


def evaluate(expression):
    """Evaluate a simple integer arithmetic expression.

    Supports +, -, *, / with standard precedence and parentheses; division
    is floor division on ints and raises ZeroDivisionError on divide by
    zero.  Unary minus (and unary plus) are supported.  The result is an
    int.  Malformed expressions and unknown tokens raise ValueError.
    """
    if not isinstance(expression, str):
        raise ValueError("expression must be a string")
    return _Parser(_tokenize(expression)).parse()
