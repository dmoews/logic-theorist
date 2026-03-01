# Python 3

import argparse

argparser = argparse.ArgumentParser()
argparser.add_argument('--prove', help = 'Expression to prove')
argparser.add_argument('--source', help = 'Source file')
argparser.add_argument('--trace', action = 'store_true')
argparser.add_argument('--info', action = 'store_true')
args = argparser.parse_args()

print('Hi')
if args.info:
    print('To prove:', args.prove)
if args.source is not None:
    print('Source:', args.source)
if args.trace:
    print('Tracing enabled')
    print('Theorems:')
    f = open('theorem-list.txt', 'r')
    print(f.read(), end = '')
    f.close()
