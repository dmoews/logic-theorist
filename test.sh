#!/usr/bin/sh
python3 test.py 'python3 analyze_output.py' analyze_output.test analyze_output.usage
python3 test.py 'python3 logic.py' logic.test logic.usage
python3 test.py 'python3 run_logic.py' run_logic.test run_logic.usage
