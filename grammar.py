# Python 3

# Context-free grammar classes

# David Moews, Feb. 2026.  Released into the public domain, CC0.

from __future__ import annotations

import typing

class Production(typing.NamedTuple):
    lhs: str
    name: typing.Any
    rhs: tuple[str]

class ParseTree(typing.NamedTuple):
    production: Production
    children: tuple[ParseTree]

    def tokify(self, is_nonterminal):
        rv = []
        j = 0
        for t in self.production.rhs:
            if is_nonterminal(t):
                rv.extend(self.children[j].tokify(is_nonterminal))
                j += 1
            else:
                rv.append(t)
        assert j == len(self.children)
        return rv

class Grammar:
    def __init__(self, is_nonterminal):
        self.is_nonterminal = is_nonterminal
        self.productions_ = {}
        self.nonterminal_set = set()

    def is_terminal(self, t):
        return not self.is_nonterminal(t)

    def add_production(self, name, l, r):
        if not self.is_nonterminal(l):
            print('Error, LHS not nonterminal')
            return
        if l not in self.productions_:
            self.productions_[l] = set()
            self.nonterminal_set.add(l)
        p = Production(l, name, tuple(r))
        self.productions_[l].add(p)
        for t in r:
            if self.is_nonterminal(t):
                self.nonterminal_set.add(t)

    def productions(self, l):
        return frozenset(self.productions_.get(l, set()))

    def lhses(self):
        return self.productions_.keys()

    def nonterminals(self):
        return frozenset(self.nonterminal_set)

    def read_from(self, f, assignment_mark):
        self.read_from_string(f.read(), assignment_mark)

    def read_from_string(self, s, assignment_mark):
        line_no = 0

        for l in s.split('\n'):
            line_no += 1
            if l[ : 1] == '#':
                continue
            l = l.split()
            if len(l) == 0:
                continue       # Ignore blank line
            if not self.is_nonterminal(l[0]):
                print('Error, LHS not nonterminal')
                continue
            if len(l) < 2:
                print('Error, no assignment sign')
                continue
            if l[1] != assignment_mark:
                print('Error,', assignment_mark, 'not present')
                continue
            self.add_production('line' + str(line_no), l[0], l[2 : ])
