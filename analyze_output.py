# Python 3

#
# Analyze output of logic.py or run_logic.py to verify that it makes sense
# and to extract the proof which was found, if any.
#

# David Moews, Feb. 2026.  Released into the public domain, CC0.

import argparse
import sys

import utils

def flood_fill(proven_dict, visited, st, fin):
    if st == fin:
        return []
    if st in visited:
        return None
    visited.add(st)
    for next in proven_dict.get(st, {}):
        f = flood_fill(proven_dict, visited, next, fin)
        if f is not None:
            method, thm = proven_dict[st][next]
            return f + [(method, thm)]
    return None

def has_proof(proven_dict, problem):
    return flood_fill(proven_dict, set(), None, problem)

def is_backward_chain(rp, proved, thm, debug_):
    if rp is None:
        return False
    if rp.production != utils.imp_prod or proved.production != utils.imp_prod:
        return False
    thm_sub = utils.ParseTree(utils.imp_prod,
                              [rp.children[1], proved.children[1]])
    if utils.is_substitution_instance(thm, thm_sub, debug_) is None:
        return False
    return proved.children[0] == rp.children[0]

def is_forward_chain(rp, proved, thm, debug_):
    if rp is None:
        return False
    if rp.production != utils.imp_prod or proved.production != utils.imp_prod:
        return False
    thm_sub = utils.ParseTree(utils.imp_prod,
                              [proved.children[0], rp.children[0]])
    if utils.is_substitution_instance(thm, thm_sub, debug_) is None:
        return False
    return proved.children[1] == rp.children[1]

def add_to_dict(proven_dict, t_list, ln, debug_):
    i = ln.find('theorem')
    if i < 0:
        return False
    ln_1 = ln[: i]
    ln_2 = ln[i + 7 :]
    j = ln_2.find('remaining-problem')
    if j >= 0:
        ln_3 = ln_2[j + 17 : ]
        ln_2 = ln_2[ : j]
        rp = utils.get_wff(ln_3)
        if rp is None:
            return False
        if not (   'PROOF_FWD:'  in ln
                or 'PROOF_BACK:' in ln
                or 'PROOF_DET:'  in ln
               ):
            return False
    else:
        rp = None
        if 'PROOF_SUB:' not in ln:
            return False

    i = ln_1.find('successfully proved')
    if i < 0:
        return False
    ln_1 = ln_1[i + 19 : ]
    i = ln_1.find('by')
    if i < 0:
        return False
    ln_1a = ln_1[i + 2 : ].strip()
    ln_1 = ln_1[ : i]
    proved = utils.get_wff(ln_1)
    if proved is None:
        return False
    thm = utils.get_wff(ln_2)
    if thm is None or thm not in t_list:
        return False
    match ln_1a:
        case 'detachment':
            if rp is None:
                return False
            major_prem = utils.ParseTree(utils.imp_prod, [rp, proved])
            if utils.is_substitution_instance(thm, major_prem, debug_) is None:
                return False
        case 'backward-chain':
            if not is_backward_chain(rp, proved, thm, debug_):
                return False
        case 'forward-chain':
            if not is_forward_chain(rp, proved, thm, debug_):
                return False
        case 'substitution':
            if utils.is_substitution_instance(thm, proved, debug_) is None:
                return False
            if rp is not None:
                return False
        case _:
            return False
    if rp not in proven_dict:
        proven_dict[rp] = {}
    proven_dict[rp][proved] = (ln_1a, thm)
    return True



# Callback for additional checking if desired
def main(callback):
    s = -1
    n = np = nnp = 0

    argparser = argparse.ArgumentParser(epilog='''
    Analyze the output printed by logic.py to try to extract the proof found,
    if any, and summarize the results.  To do this, analyze_output.py needs
    to know the axioms and theorems input to logic.py and the expression it
    was trying to prove.  These can be printed by using the --info option
    with logic.py.
    ''')
    argparser.add_argument('--source',
              help = 'input file to analyze (default: stdin)')
    argparser.add_argument('--debug', action = 'store_true',
              help = 'print debugging info')

    args = argparser.parse_args()

    debug_ = args.debug

    if args.source is not None:
        try:
            f = open(args.source, 'r')
        except:
            print("Error: Can't open source file", file = sys.stderr)
            exit()
    else:
        f = sys.stdin

    upper_to_lower = {ord('A') : 'a', ord('B') : 'b',
                      ord('C') : 'c', ord('D') : 'd'}

    for l in f.readlines():
        l = l.strip()
        if callback is not None and callback(l):
            continue
        if l[ : 1] == '#' or l == '':
            continue

        if s == -1 and l[ : 6] == 'Trying':
            problem = utils.get_wff(l[6 : ])
            if problem is None:
                print("Error: Can't parse expression to prove",
                      file = sys.stderr)
            else:
                n += 1
                s = 0
            continue
        if s == 0 and l == 'Starting theorem list:':
            t_list = []
            s = 1
            continue
        if s == 1:
            if l == 'End theorem list':
                s = 2
                proven_dict = {}
            else:
                t = utils.get_wff(l)
                if t is None:
                    print("Error: Can't parse theorem in theorem list",
                          file = sys.stderr)
                else:
                    t_list.append(t)
            continue
        if s == 2:
            if l in ['Proof found', 'Proof not found']:
                l_pf = (l == 'Proof found')
                pf = has_proof(proven_dict, problem)
                if pf is not None:
                    np += 1
                    if not l_pf:
                        print("Error: proof found but program didn't think so",
                              file = sys.stderr)
                    print('Proven:', ' '.join(utils.tokify(problem)))
                    print('Proof:')
                    for reason, thm in pf:
                        print('    ', reason, 'using axiom or theorem',
                                      ' '.join(utils.tokify(thm)))
                else:
                    nnp += 1
                    if l_pf:
                        print("Error: proof not found but program didn't think so",
                              file = sys.stderr)
                    print('Not proven:', ' '.join(utils.tokify(problem)))
                s = -1
                problem = None
                t_list = None
                proven_dict = None
            elif 'successfully proved' in l:
                if not add_to_dict(proven_dict, t_list, l, debug_):
                    print("Error in proof step '" + l + "'", file = sys.stderr)
            continue

    if args.source is not None:
        f.close()

    if s != -1:
        print('Error: input file ended in the middle of a problem',
              file = sys.stderr)

    print('Result:', n, 'problems', np, 'proven', nnp, 'not proven')



if __name__ == '__main__':
    main(None)
