from pathlib import Path
p=Path(r'C:\JARVIS\tests\unit\test_agent_tools.py')
s=p.read_text(encoding='utf-8')
if not s.endswith('\\n'):
    raise SystemExit('Expected escaped newline marker not found')
s=s[:-2]+'\n'
p.write_text(s,encoding='utf-8')
print('FIXED_TEST_FILE_TRAILING_ESCAPE')
