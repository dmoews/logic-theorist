# Python 3

# Get code from orig-logic-routines.txt;
# check that it's the same as the code in transcription.txt.

import argparse

argparser = argparse.ArgumentParser(epilog='''
Check the source code transcribed in orig-logic-routines.txt against that
in transcription.txt.
''')

# Discard return value
argparser.parse_args()

routines = {}

pages = {}

def add_fields(fields, routine, dct):
    if routine not in dct:
        dct[routine] = []
    dct[routine].append(fields)

#
# Read code from transcription.txt.
#

first_oper_line = True
code_columns_columns = []
routine_name = []
last_line_blank = []

def add_code(line):
   global first_oper_line
   global code_columns_columns
   global routine_name
   global last_line_blank

   line = line.rstrip()

   if 'Primitives' in line:
       routine_name = []
       code_columns_columns = []
       last_line_blank = []
       return

   # Skip first OPER line
   if 'OPER' in line and first_oper_line:
       first_oper_line = False
       return

   j = 0
   while True:
       k = line.find('OPER', j)
       if k < 0:
           break

       k0 = max(k - 13, 0)
       code_columns = [line.rindex(field, k0, k + 13)
                          for field in ['A', 'OPER', 'L', 'C', 'R', 'B']]
       # B column has width 2
       code_columns.append(code_columns[-1] + 2)
       # Allow for preceding - sign in OPER
       code_columns[1] -= 1

       code_columns_columns.append(code_columns)
       last_line_blank.append(False)
       routine_name.append(None)
       j = k + 1

   # Process line(s) of code, if present
   for j in range(len(code_columns_columns)):

       code_columns = code_columns_columns[j]
       if code_columns is None:
           continue

       fields = [line[code_columns[i] : code_columns[i + 1]].strip()
                   for i in range(6)]

       # Hack to handle misaligned columns in two lines of the CX routine

       if fields[1] == '-TV   C':
           assert fields[2] == ''
           fields[1] = '-TV'
           fields[2] = 'C'
       elif fields[1] == '-CN   L':
           assert fields[2] == 'C'
           assert fields[3] == ''
           fields[1] = '-CN'
           fields[2] = 'L'
           fields[3] = 'C'

       fields[1] = fields[1].translate({ord('→') : '->'})

       # Starting line
       if fields[1] == 'OPER':
           assert routine_name[j] is None
           continue

       if routine_name[j] is None:
           if fields != [''] * 6:
               routine_name[j] = fields[1]

           continue

       if fields == [''] * 6:
           if last_line_blank[j]:
               code_columns_columns[j] = None

           last_line_blank[j] = True
           continue

       last_line_blank[j] = False

       # Handle parenthesized pseudo-opcodes
       if fields[1][0] == '(':
           opcode = line[code_columns[1] : ]
           opcode = opcode[ : opcode.rindex(')') + 1].strip()
           fields = [fields[0], opcode, '', '', '', '']

       add_fields(fields, routine_name[j], routines)



with open('transcription.txt', 'r') as f:
    for l in f.readlines():
        add_code(l)

#
# Read code from orig-logic-routines.txt.
#

orig_logic_routines = {}

routine_name = None

def add_code_2(line):
    global routine_name

    line = line.rstrip()
    if line == '' or line[0] == '#':
        return

    if line[0] == '!':
        fields = line.split()
        assert fields[0] == '!' and len(fields) in [1, 2]
        routine_name = fields[1] if len(fields) == 2 else None
        return

    if routine_name is None:
        return

    # Process line of code

    if line[0] in 'ABCDEFGH' and line[1] == ':':
        label = line[0]
    else:
        assert line[ : 2] == '  '
        label = ''

    line = line[2 : ]

    fields = ([label] + line.split() + [''] * 6)[ : 6]
    for i in range(6):
        if fields[i] == '-':
            fields[i] = ''

    # Handle parenthesized pseudo-opcodes
    if fields[1][0] == '(':
        fields = [label, line.strip(), '', '', '', '']

    add_fields(fields, routine_name, orig_logic_routines)



with open('orig-logic-routines.txt', 'r') as f:
    for l in f.readlines():
        add_code_2(l)

#
# Check to see if the two codes are equal.
#

if orig_logic_routines != routines:
    print('Verification failed')
    exit()

print('Verification OK')
print()
print('Code:')
print()

for name, codes in routines.items():
    print('Routine', name + ':')
    print()
    for fields in codes:
        print('%1s %7s %1s %1s %1s %1s' % tuple(fields))
    print()
