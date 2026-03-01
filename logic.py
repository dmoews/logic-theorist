# Python 3

#
# Interpreter for the abstract machine described in the report:
#
# THE LOGIC THEORY MACHINE: A COMPLEX INFORMATION PROCESSING SYSTEM
# Allen Newell, Herbert A. Simon
# P-868
# RAND Corporation
# July 12, 1956
# Revised
#

# David Moews, Feb. 2026.  Released into the public domain, CC0.

from __future__ import annotations
from dataclasses import dataclass
import argparse
import copy
import sys
import traceback
from typing import Any, ClassVar

import utils


@dataclass
class Element:
    g: int   # # of negations
    v: bool  # is variable?
    f: bool  # is free?
    c: str   # -> or v
    n: str   # variable name
    p: str   # position (LRLR...)
    a: int   # location of expression in storage
    u: bool  # unit flag

    an_empty_element: ClassVar[Element]

    def is_empty(self):
        return self == Element.an_empty_element

    def abbrev(self):
        return ('~' * self.g + self.c + self.n
                          + ' @ ' + (self.p if self.p != '' else '<root>')
                          + ' in ' + str(self.a)
                          + (' free' if self.f else '')
                          + (' var' if self.v else '')
                          + (' unit' if self.u else '')
               )

    def empty():
        return Element(0, False, False, '', '', '', 0, False)

    def new_var(name, lr_string, loc):
        return Element(0, True, False, '', name, lr_string, loc, True)

    def new_conn(conn, lr_string, loc):
        return Element(0, False, False, conn, '', lr_string, loc, False)

Element.an_empty_element = Element.empty()


@dataclass
class Working:
    e: Element # Expression
    h: int     # # of variables
    j: int     # # of distinct variables
    k: int     # # of levels (depth)

    def abbrev(self):
        return (self.e.abbrev()
                + (' h=' + str(self.h) if self.h != 0 else '')
                + (' j=' + str(self.j) if self.j != 0 else '')
                + (' k=' + str(self.k) if self.k != 0 else '')
               )

    def empty():
        return Working(Element.empty(), 0, 0, 0)


@dataclass
class Instruction:
    sense: bool # -?
    oper: str   # opcode
    l: str      # L operand
    c: str      # C operand
    r: str      # R operand
    b: int      # branch target
    text: str   # The instruction written out

    def str_to_insn(insn_str, orig_insn_text):
        fields = (insn_str.split() + ['-'] * 5)[ : 5]
        op, l, c, r, b = fields
        if op[ : 1] == '-':
            sense = True
            op = op[1 : ]
        else:
            sense = False
        return b, Instruction(sense, op, l, c, r, -1, orig_insn_text.strip())

    def get_insns(insn_strs):
        b_lab_list = []
        insn_list = []
        lab_dict = {}
        idx = 0
        for insn_str in insn_strs:
            orig_insn_text = insn_str = insn_str.rstrip()
            if insn_str == '':
                continue
            j = insn_str.find(':')
            if j >= 0:
                lab = insn_str[: j]
                insn_str = insn_str[j + 1 : ]
                lab_dict[lab] = idx
            b_lab, insn = Instruction.str_to_insn(insn_str, orig_insn_text)
            insn_list.append(insn)
            b_lab_list.append(b_lab)
            idx += 1
        for i, b_lab in enumerate(b_lab_list):
            if b_lab != '-':
                insn_list[i].b = lab_dict[b_lab]
        return insn_list


@dataclass
class Context:
    level: int
    insns: list[Instruction]
    working: list[Working]
    idx: int
    branch_idx: int
    routine: str
    l_arg: Any
    c_arg: Any
    r_arg: Any

    # The letters 'T', 'P', and 'Q' denote direct addressing
    # of three locations in the storage (rather than the usual
    # indirect addressing via A(x).)
    def wval(self, s):
        match s:
            case '-':
                return None
            case 'T' | 'P' | 'Q':
                return s
            case 'L':
                return self.l_arg
            case 'C':
                return self.c_arg
            case 'R':
                return self.r_arg
            case _:
                return (self.level, int(s) - 1)


@dataclass
class Machine:
    storage: list[list[Element]]
    routines: dict[str, list[Instruction]]

    stack: list[Context]

    gensym_ctr: int
    work_done: int
    work_limit: int
    instruction_counter: int

    input_expr: Element | None
    do_trace: bool

    # Location of theorem, subproblem and rejected subproblem lists in storage
    theorem_list: ClassVar[int] = 0
    subproblem_list: ClassVar[int] = 1
    rejected_subproblem_list: ClassVar[int] = 2

    # Return codes from do_insn
    INSN_NORMAL: ClassVar[int] = 0
    INSN_BRANCH: ClassVar[int] = 1
    INSN_RETURN: ClassVar[int] = 2
    INSN_BRANCH_RETURN: ClassVar[int] = 3
    INSN_STOP: ClassVar[int] = 4
    INSN_CALL: ClassVar[int] = 5

    def new_machine():
        return Machine([[], [], []], {},
                       [],
                       0, 0, 50, 0,
                       None, False)

    def get_w(self, addr):
        return self.stack[addr[0]].working[addr[1]]

    def extend_working(self, addr):
        while len(self.stack[addr[0]].working) <= addr[1]:
            self.stack[addr[0]].working.append(Working.empty())

    # Realize the 'T', 'P' and 'Q' locations as storage
    # locations 0, 1 and 2.
    def aval(self, addr):
        if type(addr) == type(''):
            return 'TPQ'.index(addr)
        else:
            return self.get_w(addr).e.a


    def add_routine(self, name, insns):
        self.routines[name] = insns

    def add_source_text(self, text):
        routine_name = None
        routine_text = {}

        for l in text.split('\n'):
            if l[ : 1] == '!':
                l = l.split()
                routine_name = l[1] if len(l) >= 2 else None
                continue
            elif l[ : 1] == '#' or routine_name is None:
                continue
            if routine_name not in routine_text:
                routine_text[routine_name] = []
            routine_text[routine_name].append(l)

        for nm, txt in routine_text.items():
            self.add_routine(nm, Instruction.get_insns(txt))

    def add_theorem(self, expr):
        self.storage[Machine.theorem_list].append(expr)

    def set_trace(self, trace):
        self.do_trace = trace

    def set_input(self, input):
        self.input_expr = input

    # Mark variables as free
    def mark_free(self, expr_main_element):
        for e in self.storage[expr_main_element.a]:
            if e.v:
                e.f = True

    def set_initial_stack(self, insns, working, routine_name):
        self.stack = [Context(0, insns,
                                 working,
                                 0, -1,
                                 routine_name, None, None, None)]

    #
    # Page number references are from:
    #
    #    THE LOGIC THEORY MACHINE: A COMPLEX INFORMATION PROCESSING SYSTEM
    #    Allen Newell, Herbert A. Simon
    #    P-868
    #    RAND Corporation
    #    July 12, 1956
    #    Revised
    #

    # Returns INSN_NORMAL, ..., INSN_CALL
    def do_insn(self):

        self.instruction_counter += 1

        ctxt = self.stack[-1]

        i = ctxt.insns[ctxt.idx]

        l = ctxt.wval(i.l)
        c = ctxt.wval(i.c)
        r = ctxt.wval(i.r)

        if self.do_trace:
            print('  ' * ctxt.level, ctxt.idx, i.text)

        opcode = i.oper

        if opcode in ['CC', 'CGG', 'CH', 'CJ', 'CK', 'CKG', 'CN', 'CP', 'CPS']:
            x = self.get_w(l)
            y = self.get_w(c)
        elif opcode in ['TB', 'TC->', 'TCv', 'TF', 'TGG', 'TN', 'TU', 'TV']:
            x = self.get_w(l)

        branch = False

        match opcode:

            # These operations were not formally defined in the report
            # (they are denoted there by words in parentheses)
            # but they are necessary to create the program.

            case 'READ_PROBLEM':
                while self.input_expr is None:
                    print('expr> ', end = '')
                    try:
                        i_str = input()
                    except:
                        print('Could not read expression', file = sys.stderr)
                        break
                    self.input_expr = self.read_expression(i_str)
                    if self.input_expr is None:
                        print('Could not parse expression', file = sys.stderr)

            case 'PUT_MAIN_INTO_1':
                self.extend_working((ctxt.level, 0))
                self.stack[ctxt.level].working[0] = \
                    Working(copy.copy(self.input_expr)
                                          if self.input_expr is not None
                                          else Element.empty(),
                             0, 0, 0)

            case 'STORE_1_AS_THEOREM':
                pass

            case 'STOP':
                return Machine.INSN_STOP

            case 'WRITE_NO_PROOF':
                print('Proof not found')

            case 'WRITE_PROOF':
                print('Proof found')


            #
            # These operations were also not defined in the report
            # but were added in order to write out the proof steps found.
            #
            case 'PROOF_BACK' | 'PROOF_FWD' | 'PROOF_DET':
                method = (     'detachment' if opcode == 'PROOF_DET'
                          else 'forward-chain' if opcode == 'PROOF_FWD'
                          else 'backward-chain')
                print(opcode + ': successfully proved',
                      self.str_working(self.get_w(l)),
                      'by', method, 'theorem', self.str_working(self.get_w(c)),
                      'remaining-problem', self.str_working(self.get_w(r))
                     )

            case 'PROOF_SUB':
                print('PROOF_SUB: successfully proved',
                      self.str_working(self.get_w(l)),
                      'by substitution theorem', self.str_working(self.get_w(c))
                     )


            # pp. 59, 61: Assign an unused list to A(x)
            case 'AA':
                loc = len(self.storage)
                self.storage.append([])
                self.extend_working(l)
                self.get_w(l).e.a = loc

            # Used on p. 51, but never defined.
            # Interpreted as the same as AA, but in
            # addition clearing P(x).
            case 'AM':
                loc = len(self.storage)
                self.storage.append([])
                self.extend_working(l)
                self.get_w(l).e.a = loc
                self.get_w(l).e.p = ''

            # pp. 20, 54, 56: Assign E(x) an unused name
            case 'AN':
                self.extend_working(l)
                self.get_w(l).e.n = 'gensym' + str(self.gensym_ctr)
                self.gensym_ctr += 1


            # p. 49: Branch to b (-> b).  See also p. 22.
            case 'B':
                branch = True

            # BHB: p. 49: In higher instruction, -> b.  See also p. 22.
            # BHN: p. 49: In higher instruction, -> next.  See also p. 22.
            case 'BHB' | 'BHN':
                self.stack.pop()
                if opcode[2] == 'B':
                    self.stack[-1].idx = self.stack[-1].branch_idx
                    return Machine.INSN_BRANCH_RETURN
                else:
                    return Machine.INSN_RETURN


            # pp. 21, 53: If C(x) = C(y), -> b
            case 'CC':
                branch = x.e.c == y.e.c

            # p. 53: If G(x) > G(y), -> b
            case 'CGG':
                branch = x.e.g > y.e.g

            # p. 58: If H(x) = H(y), -> b
            case 'CH':
                branch = x.h == y.h

            # p. 58: If J(x) = J(y), -> b
            case 'CJ':
                branch = x.j == y.j

            # p. 58: If K(x) = K(y), -> b
            case 'CK':
                branch = x.k == y.k

            # pp. 50, 58: If K(x) > K(y), -> b
            case 'CKG':
                branch = x.k > y.k

            # pp. 53, 54, 59: If N(x) = N(y), -> b
            case 'CN':
                branch = x.e.n == y.e.n

            # p. 61: If P(x) = P(y), -> b
            case 'CP':
                branch = x.e.p == y.e.p

            # pp. 54, 59, 61: If E(x) subelement of E(y), -> b
            #                 (P(x) \supset P(y)).
            case 'CPS':
                x = x.e.p
                y = y.e.p
                branch = len(x) >= len(y) and x[ : len(y)] == y

            # p. 50: If work done > limit, -> b.
            case 'CWG':
                branch = self.work_done > self.work_limit


            # p. 50: Erase E(x) in A(y).
            # It's not stated how E is located; I am using the A and P fields.
            case 'E':
                y_a = self.aval(c)
                x = self.get_w(l).e
                ok = False
                for j, es in enumerate(self.storage[y_a]):
                    if es.a == x.a and es.p == x.p:
                        ok = True
                        break
                assert ok
                del self.storage[y_a][j]


            # p. 18
            # p. 49: Find the first E in A(x) and put in y; if none, -> b
            case 'FEF':
                x_a = self.aval(l)
                if len(self.storage[x_a]) == 0:
                    branch = True
                else:
                    self.extend_working(c)
                    self.get_w(c).e = copy.copy(self.storage[x_a][0])
                    branch = False

            # p. 18
            # p. 49: Find the E in A(x) next after E(y), put in y; then -> b
            #        If none (end of list), -> next
            # It's not stated how E is located; I am using the A and P fields.
            case 'FEN':
                x_a = self.aval(l)
                y = self.get_w(c).e
                ok = False
                for j, es in enumerate(self.storage[x_a]):
                    if es.a == y.a and es.p == y.p:
                        ok = True
                        break
                if not ok or j == len(self.storage[x_a]) - 1:
                    branch = False
                else:
                    self.get_w(c).e = copy.copy(self.storage[x_a][j + 1])
                    branch = True

            # p. 49: FL/FR: Find EL(x) (or ER(x)) and put in y; if none, leave y blank
            # pp. 53, 55: FM: Find EM(x) and put in y
            # See also p. 18, and p. 13 for FR
            # Does not branch according to pp. 49, 53, 55
            case 'FL' | 'FM' | 'FR':
                x_a = self.aval(l)
                self.extend_working(c)
                if opcode[1] == 'M':
                    y_p = ''
                else:
                    y_p = self.get_w(l).e.p + opcode[1]
                fnd = False
                for es in self.storage[x_a]:
                    if es.p == y_p:
                        self.get_w(c).e = copy.copy(es)
                        fnd = True
                        break

                if not fnd:
                    # Unclear if this is what we should do in M case.
                    self.get_w(c).e = Element.empty()


            # p. 61: Add L (or R) to the front of P(x).
            case 'HAPL' | 'HAPR':
                self.get_w(l).e.p = opcode[3] + self.get_w(l).e.p

            # p. 61: Add P(x) to the front of P(y).
            case 'HAPP':
                x = self.get_w(l).e.p
                self.get_w(c).e.p = x + self.get_w(c).e.p

            # p. 61: Subtract P(x) from the front of P(y).
            case 'HSPP':
                x = self.get_w(l).e.p
                y = self.get_w(c).e.p
                assert len(y) >= len(x) and y[ : len(x)] == x
                self.get_w(c).e.p = self.get_w(c).e.p[len(x) : ]


            # pp. 20, 54, 55: NAG x adds 1 to G(x)
            case 'NAG':
                self.get_w(l).e.g += 1

            # p. 54: Add G(x) to G(y).
            case 'NAGG':
                self.get_w(c).e.g += self.get_w(l).e.g

            # p. 59: Add 1 to H(x)
            case 'NAH':
                self.get_w(l).h += 1

            # p. 59: Add 1 to J(x)
            case 'NAJ':
                self.get_w(l).j += 1

            # p. 58: Add 1 to K(x)
            case 'NAK':
                self.get_w(l).k += 1

            # p. 52: Add 1 to work done
            case 'NAW':
                self.work_done += 1

            # p. 55: Subtract 1 from G(x).
            case 'NSG':
                assert self.get_w(l).e.g >= 1
                self.get_w(l).e.g -= 1

            # p. 53: Subtract G(x) from G(y).
            case 'NSGG':
                assert self.get_w(c).e.g >= self.get_w(l).e.g
                self.get_w(c).e.g -= self.get_w(l).e.g


            # p. 54: Put C(x) = v
            case 'PCv':
                self.extend_working(l)
                self.get_w(l).e.c = 'v'

            # pp. 51, 55: Put C(x) = ->
            case 'PC->':
                self.extend_working(l)
                self.get_w(l).e.c = '->'

            # pp. 20, 49: Put E(x) in E(y) (E(x) unchanged)
            case 'PE':
                self.extend_working(c)
                self.get_w(c).e = copy.copy(self.get_w(l).e)

            # Not found in P-868, and not used in the Logic Theorist;
            # only used to test the interpreter.
            # Make F(x) true.
            case 'PF':
                self.extend_working(l)
                self.get_w(l).e.f = True

            # Introduced opcode: for bug fix, not found in original report
            # Make F(x) false.
            case 'PFB':
                self.extend_working(l)
                self.get_w(l).e.f = False

            # p. 58: Put K(x) in K(y)
            case 'PK':
                self.extend_working(c)
                self.get_w(c).k = self.get_w(l).k

            # Never specified, but probably means the same as "PA",
            # which puts A(x) in A(y) (p. 61)
            case 'PM':
                self.extend_working(c)
                self.get_w(c).e.a = self.get_w(l).e.a

            # p. 55: Make E(x) a unit
            case 'PU':
                self.extend_working(l)
                self.get_w(l).e.u = True

            # p. 55: Make U(x) blank
            case 'PUB':
                self.extend_working(l)
                self.get_w(l).e.u = False

            # Not found in P-868, and not used in the Logic Theorist;
            # only used to test the interpreter.
            # Make V(x) true.
            case 'PV':
                self.extend_working(l)
                self.get_w(l).e.v = True


            # p. 19, 49: Store E(x) in the storage memory, in the
            # original location if present (indexed by P);
            # if not, place at the end.
            case 'S':
                x_a = self.aval(l)
                x = copy.copy(self.get_w(l).e)
                ok = False
                for j in range(len(self.storage[x_a])):
                    if self.storage[x_a][j].p == x.p:
                        self.storage[x_a][j] = x
                        ok = True
                        break
                if not ok:
                    self.storage[x_a].append(x)

            # pp. 19, 49: Put E(x) into storage at the end of A(y)
            case 'SEN':
                x = copy.copy(self.get_w(l).e)
                y_a = self.aval(c)
                self.storage[y_a].append(x)


            # Branch if E(x) is blank (p. 58)
            case 'TB':
                 branch = x.e.is_empty()

            # If C(x) is "v", transfer control
            # (never specified, but obvious)
            case 'TCv':
                branch = x.e.c == 'v'

            # pp. 21, 49: If C(x) is "->", transfer control
            case 'TC->':
                branch = x.e.c == '->'

            # p. 53: If E(x) is free, -> b
            case 'TF':
                branch = x.e.f

            # p. 55: If G(x) > 0, -> b
            case 'TGG':
                branch = x.e.g > 0

            # p. 56: If E(x) has a name, -> b
            case 'TN':
                branch = x.e.n != ''

            # pp. 21, 58, 59: If E(x) is a unit, transfer control
            case 'TU':
                branch = x.e.u

            # p. 49: If E(x) is a variable, -> b
            case 'TV':
                branch = x.e.v


            case _:
                # Call subroutine

                if i.sense:
                    ctxt.branch_idx = ctxt.idx + 1
                    ctxt.idx = i.b
                else:
                    ctxt.idx += 1
                    ctxt.branch_idx = i.b
                ctxt = Context(ctxt.level + 1,
                               self.routines[opcode],
                               [], 0, -1,
                               opcode, l, c, r)
                self.stack.append(ctxt)
                assert self.stack[-1].level == len(self.stack) - 1
                return Machine.INSN_CALL

        # Don't branch if no branch target
        if (branch ^ i.sense) and i.b != -1:
            ctxt.idx = i.b
            return Machine.INSN_BRANCH
        else:
            ctxt.idx += 1
            return Machine.INSN_NORMAL


    # Print expression from element.
    def str_element(self, e):
        if e.c == '':
            if e.f:
                s = e.n.upper()
            else:
                s = e.n.lower()
        else:
            storage_list = self.storage[e.a]
            locn = e.p
            s = ('( ' + self.str_storage(storage_list, locn + 'L')
                      + ' ' + ('\\/' if e.c == 'v' else e.c) + ' '
                      + self.str_storage(storage_list, locn + 'R')
                      + ' )')
        return '~ ' * e.g + s

    # Print expression from location in storage list.
    def str_storage(self, storage_list, locn):
        for e in storage_list:
            if e.p == locn:
                return self.str_element(e)
        return '<missing>'

    # Print expression from working memory.
    def str_working(self, w):
        return self.str_element(w.e)


    # Returns top element in tree
    def get_element_tree(self, parse_tree, lr_string, loc):

        n = parse_tree.production

        match n:
            case utils.neg_prod:
                element = self.get_element_tree(parse_tree.children[0],
                                                lr_string, loc)
                element.g = element.g + 1

            case utils.imp_prod | utils.or_prod:
                conn = '->' if n == utils.imp_prod else 'v'
                # Throw away return value
                self.get_element_tree(parse_tree.children[0],
                                      lr_string + 'L', loc)
                self.get_element_tree(parse_tree.children[1],
                                      lr_string + 'R', loc)
                element = Element.new_conn(conn, lr_string, loc)
                self.storage[loc].append(element)

            case _:
                element = Element.new_var(parse_tree.production.rhs[0],
                                          lr_string, loc)
                self.storage[loc].append(element)

        return element

    # Read expression, return main element (or None on failure.)
    def read_expression(self, s):
        e = utils.get_wff(s)
        if e is None:
            print('Parse nonexistent or ambiguous', file = sys.stderr)
            return None
        loc = len(self.storage)
        self.storage.append([])
        result = self.get_element_tree(e, '', loc)
        return result



def main():
    argparser = argparse.ArgumentParser(epilog='''
Run the IPL-I interpreter on the given source code with the given input list
of theorems and axioms.  The interpreter will try to run the routine 'Ex'.
''')
    argparser.add_argument('--prove', metavar = 'EXPRESSION',
              help = 'expression to prove (default: ask the user)')
    argparser.add_argument('--source',
              help = 'input file for source code (default: logic-routines.txt)')
    argparser.add_argument('--theorems',
              help = 'input file for known axioms and theorems (default: theorem-list.txt)')
    argparser.add_argument('--info', action = 'store_true',
              help = 'Print information about theorem list and expression to prove')
    argparser.add_argument('--trace', action = 'store_true',
              help = 'Print out all instructions executed (very verbose)')

    args = argparser.parse_args()

    machine = Machine.new_machine()

    # Read in routines

    source_fn = args.source
    if source_fn is None:
        source_fn = 'logic-routines.txt'

    try:
        f = open(source_fn, 'r')
    except:
        print("Can't open source file", file = sys.stderr)
        exit()

    machine.add_source_text(f.read())
    f.close()

    # Read in theorem list

    theorem_fn = args.theorems
    if theorem_fn is None:
        theorem_fn = 'theorem-list.txt'

    theorem_list_text = []

    try:
        f = open(theorem_fn, 'r')
    except:
        print("Can't open theorem file", file = sys.stderr)
        f = None

    if f is not None:
        for l in f.readlines():
            theorem_list_text.append(l)
            if l[ : 1] == '#' or l.strip() == '':
                continue
            e_main = machine.read_expression(l)
            if e_main is None:
                print('Bad theorem in input theorem list', file = sys.stderr)
            else:
                machine.mark_free(e_main)
                machine.add_theorem(copy.copy(e_main))

        f.close()

    theorem_list_text = ''.join(theorem_list_text)

    machine.set_trace(args.trace)

    input_expr = None

    if args.prove:
        input_expr = machine.read_expression(args.prove)
        if input_expr is None:
            print('Could not parse expression', file = sys.stderr)
        else:
            machine.set_input(input_expr)

    if args.info:
        if input_expr is not None:
            print('Trying', args.prove)
        print('Starting theorem list:')
        print(theorem_list_text, end = '')
        print('End theorem list')

    try:
        _, insn = Instruction.str_to_insn('Ex', 'Ex')
        machine.set_initial_stack([insn], [], 'Prover')
        while machine.do_insn() != Machine.INSN_STOP:
            pass
    except:
        traceback.print_exc()
        print('Failed', file = sys.stderr)

    print('Work done', machine.work_done,
          'instructions executed', machine.instruction_counter)



if __name__ == '__main__':
    main()
