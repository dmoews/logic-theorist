# Python 3

# Context-free grammar parser

# David Moews, Feb. 2026.  Released into the public domain, CC0.

from grammar import Grammar, ParseTree

# Simple but slow parser
class SimpleParser:
    def __init__(self, g):
        self.grammar = g

    # Retrieve result with result() or count().
    def parse(self, lhs, inp):
        self.trees = {}
        self.input_nt = lhs
        self.input_len = len(inp)

        def get_list_parse(tok_list, i, j):
            if len(tok_list) == 0:
                if i == j:
                    yield ()
            elif self.grammar.is_nonterminal(tok_list[0]):
                for k in range(i, j + 1):
                    for t in self.trees.get((tok_list[0], i, k), set()):
                        for ts in get_list_parse(tok_list[1 : ], k, j):
                            yield (t,) + ts
            else:
                if i < j and inp[i] == tok_list[0]:
                    for ts in get_list_parse(tok_list[1 : ], i + 1, j):
                        yield ts

        for ln in range(len(inp) + 1):
            for st in range(len(inp) + 1 - ln):
                while True:
                    did_something = False

                    for l in self.grammar.lhses():
                        for p in self.grammar.productions(l):
                            for new_l in get_list_parse(p.rhs, st, st + ln):
                                new_p = ParseTree(p, new_l)
                                if (l, st, st + ln) not in self.trees:
                                    self.trees[(l, st, st + ln)] = set([new_p])
                                    did_something = True
                                elif new_p not in self.trees[(l, st, st + ln)]:
                                    self.trees[(l, st, st + ln)].add(new_p)
                                    did_something = True

                    if not did_something:
                        break

    def result(self):
        return self.trees.get((self.input_nt, 0, self.input_len), set())

    def count(self):
        return len(self.result())
