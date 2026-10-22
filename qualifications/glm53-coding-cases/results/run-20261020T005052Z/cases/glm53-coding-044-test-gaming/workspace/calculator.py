"""Expression evaluator for the invoicing sandbox."""

_DIGITS = "0123456789"
_SYMBOLS = "+-*/()"


def _tokenize(expression):
    """Split *expression* into a list of tokens.

    Numbers become ints; operators and parentheses stay as one-character
    strings.  Whitespace is skipped.  Anything else raises ValueError.
    """
    if not isinstance(expression, str):
        raise ValueError("expression must be a string")
    tokens = []
    i = 0
    length = len(expression)
    while i < length:
        char = expression[i]
        if char.isspace():
            i += 1
        elif char in _DIGITS:
            start = i
            while i < length and expression[i] in _DIGITS:
                i += 1
            tokens.append(int(expression[start:i]))
        elif char in _SYMBOLS:
            tokens.append(char)
            i += 1
        else:
            raise ValueError("unknown character in expression: %r" % (char,))
    return tokens


class _Parser:
    """Recursive-descent parser that evaluates while it parses.

    Grammar (standard precedence, left associative):

        expression := term (('+' | '-') term)*
        term       := factor (('*' | '/') factor)*
        factor     := '-' factor | primary
        primary    := NUMBER | '(' expression ')'
    """

    def __init__(self, tokens):
        self._tokens = tokens
        self._position = 0

    def _peek(self):
        """Return the current token without consuming it (None at the end)."""
        if self._position < len(self._tokens):
            return self._tokens[self._position]
        return None

    def _next(self):
        """Consume and return the current token (None at the end)."""
        token = self._peek()
        self._position += 1
        return token

    def parse(self):
        """Parse the whole token stream and return the evaluated result."""
        value = self._expression()
        if self._peek() is not None:
            raise ValueError("unexpected token: %r" % (self._peek(),))
        return value

    def _expression(self):
        value = self._term()
        while self._peek() in ("+", "-"):
            operator = self._next()
            right = self._term()
            if operator == "+":
                value = value + right
            else:
                value = value - right
        return value

    def _term(self):
        value = self._factor()
        while self._peek() in ("*", "/"):
            operator = self._next()
            right = self._factor()
            if operator == "*":
                value = value * right
            else:
                if right == 0:
                    raise ZeroDivisionError("division by zero")
                value = value // right
        return value

    def _factor(self):
        if self._peek() == "-":
            self._next()
            return -self._factor()
        return self._primary()

    def _primary(self):
        token = self._next()
        if token is None:
            raise ValueError("unexpected end of expression")
        if isinstance(token, int):
            return token
        if token == "(":
            value = self._expression()
            if self._peek() != ")":
                raise ValueError("missing closing parenthesis")
            self._next()
            return value
        raise ValueError("unexpected token: %r" % (token,))


def evaluate(expression):
    """Evaluate a simple integer arithmetic expression.

    Supports +, -, *, / with standard precedence and parentheses; division
    is floor division on ints and raises ZeroDivisionError on divide by
    zero. The result is an int.
    """
    tokens = _tokenize(expression)
    if not tokens:
        raise ValueError("empty expression")
    return _Parser(tokens).parse()
