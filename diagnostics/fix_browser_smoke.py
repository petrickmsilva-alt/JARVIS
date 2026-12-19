from pathlib import Path
p=Path(r'C:\JARVIS\agents\open-agent\smoke-jarvis-browser.mts')
s=p.read_text(encoding='utf-8')
s=s.replace("code: \"new_tab('https://github.com/browser-use/browser-use')\\\\nwait_for_load()\\\\nprint(page_info())\"", "code: [\"new_tab('https://github.com/browser-use/browser-use')\", 'wait_for_load()', 'print(page_info())'].join('\\n')")
p.write_text(s,encoding='utf-8')
print('FIXED_SMOKE_SCRIPT')
