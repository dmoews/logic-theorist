# Python 3

# Parsing and unification utilities.

# David Moews, Feb. 2026.  Released into the public domain, CC0.

from grammar import Grammar, ParseTree
from simple_parser import SimpleParser

def is_nonterminal(t):
    return t[ : 1] == '$'

def tokify(tree):
    return tree.tokify(is_nonterminal)

# May return None on failure
def get_wff(s):
    sp = SimpleParser(the_grammar)
    t_s = s.split()
    sp.parse('$wff', t_s)
    r = sp.result()
    if len(r) != 1:
        return None
    r = next(iter(r))
    assert tokify(r) == t_s
    return r

def str_subst_dict(subst_dict):
    if subst_dict is None:
        return 'None'
    rv = []
    for k, v in subst_dict.items():
        assert len(k.rhs) == 1
        rv.extend([k.rhs[0], ':'])
        rv.extend(tokify(v))
        rv.append('  ')
    return ' '.join(rv)

def is_substitution_instance_1(thm, wff, subst_dict):
    t_c = len(thm.children)
    w_c = len(wff.children)
    if t_c == 0:
        if (subst_dict is None
            or
            thm.production.rhs[0] not in ['A', 'B', 'C', 'D']
           ):
            if thm.production == wff.production:
                assert thm == wff
                return True
            else:
                return False
        if thm.production in subst_dict:
            return is_substitution_instance_1(subst_dict[thm.production],
                                              wff, None)
        else:
            subst_dict[thm.production] = wff
            return True
    if w_c == 0:
        return False
    if w_c == 1 and t_c == 1:
        return is_substitution_instance_1(thm.children[0],
                                          wff.children[0], subst_dict)
    if w_c == 1 or t_c == 1:
        return False
    assert t_c == 2 and w_c == 2
    if thm.production == imp_prod and wff.production == or_prod:
        if wff.children[0].production == neg_prod:
            return (is_substitution_instance_1(thm.children[0],
                                               wff.children[0].children[0],
                                               subst_dict)
                    and
                    is_substitution_instance_1(thm.children[1],
                                               wff.children[1], subst_dict))
        else:
            return False
    elif thm.production == or_prod and wff.production == imp_prod:
        if thm.children[0].production == neg_prod:
            return (is_substitution_instance_1(thm.children[0].children[0],
                                               wff.children[0],
                                               subst_dict)
                    and
                    is_substitution_instance_1(thm.children[1],
                                               wff.children[1], subst_dict))
        elif (len(thm.children[0].children) == 0
                  and subst_dict is not None
                  and thm.children[0].production.rhs[0] in ['A', 'B', 'C', 'D']
             ):
            if thm.children[0].production not in subst_dict:
                subst_dict[thm.children[0].production] = \
                    ParseTree(neg_prod, [wff.children[0]])
                return is_substitution_instance_1(thm.children[1],
                                                  wff.children[1],
                                                  subst_dict)
            elif (subst_dict[thm.children[0].production].production
                      == neg_prod):
                return (is_substitution_instance_1(
                           subst_dict[thm.children[0].production].children[0],
                           wff.children[0],
                           None)
                        and
                        is_substitution_instance_1(thm.children[1],
                                                   wff.children[1],
                                                   subst_dict))
            else:
                return False
        else:
            return False
    else:
        return all(is_substitution_instance_1(thm.children[i],
                                              wff.children[i], subst_dict)
                       for i in range(2))


# Returns dict on success, None on failure
def is_substitution_instance(thm, wff, debug):
    if debug:
        print('    is_subst_instance', ' '.join(tokify(wff)),
              'of', ' '.join(tokify(thm)))
    subst_dict = {}
    rv = is_substitution_instance_1(thm, wff, subst_dict)
    if debug:
        print('    is_subst_instance:', rv)
        if rv:
            print('    is_subst_instance: Substitution:',
                  str_subst_dict(subst_dict))
    if rv:
        return subst_dict
    else:
        return None

the_grammar = Grammar(is_nonterminal)
the_grammar.read_from_string('''$wff := p
$wff := q
$wff := r
$wff := s
$wff := A
$wff := B
$wff := C
$wff := D
$wff := a
$wff := b
$wff := c
$wff := d''', ':=')
the_grammar.add_production('neg', '$wff', ['~', '$wff'])
the_grammar.add_production('or', '$wff', ['(', '$wff', '\\/', '$wff', ')'])
the_grammar.add_production('imp', '$wff', ['(', '$wff', '->', '$wff', ')'])
neg_prod = None
or_prod = None
imp_prod = None
for p in the_grammar.productions('$wff'):
    if p.name == 'imp':
        assert imp_prod is None
        imp_prod = p
    if p.name == 'or':
        assert or_prod is None
        or_prod = p
    if p.name == 'neg':
        assert neg_prod is None
        neg_prod = p

assert imp_prod is not None
assert or_prod is not None
assert neg_prod is not None
