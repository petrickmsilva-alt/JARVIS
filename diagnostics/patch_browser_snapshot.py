from pathlib import Path
p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
a=s.index("    def snapshot(self, max_chars: int = 16000) -> dict[str, Any]:")
b=s.index("\n    def click(",a)
replacement='''    def snapshot(self, max_chars: int = 16000) -> dict[str, Any]:
        limit = max(1000, min(int(max_chars), 20000))
        expression = """(() => {
          const selectorFor = (el, tag, index) => {
            if (el.id) return '#' + CSS.escape(el.id);
            const name = el.getAttribute('name');
            if (name) return tag + '[name=' + JSON.stringify(name) + ']';
            const aria = el.getAttribute('aria-label');
            if (aria) return tag + '[aria-label=' + JSON.stringify(aria) + ']';
            return tag + ':nth-of-type(' + (index + 1) + ')';
          };
          const links = Array.from(document.querySelectorAll('a[href]')).slice(0,80).map((a,i) => ({
            selector: selectorFor(a, 'a', i),
            text: (a.innerText || a.getAttribute('aria-label') || '').trim().slice(0,180),
            href: a.href
          }));
          const buttons = Array.from(document.querySelectorAll('button,input[type=button],input[type=submit]')).slice(0,60).map((b,i) => ({
            selector: selectorFor(b, b.tagName.toLowerCase(), i),
            text: (b.innerText || b.value || b.getAttribute('aria-label') || '').trim().slice(0,120),
            type: (b.getAttribute('type') || '').toLowerCase(),
            disabled: !!b.disabled
          }));
          const fields = Array.from(document.querySelectorAll('input:not([type=password]):not([type=hidden]):not([type=file]),textarea,[contenteditable=true]')).slice(0,50).map((el,i) => ({
            selector: selectorFor(el, el.tagName.toLowerCase(), i),
            name: el.getAttribute('name') || '',
            id: el.id || '',
            type: el.getAttribute('type') || '',
            placeholder: el.getAttribute('placeholder') || '',
            label: el.getAttribute('aria-label') || ''
          }));
          return {
            title: document.title || '',
            url: location.href,
            text: (document.body ? document.body.innerText : '').slice(0, %d),
            links, buttons, fields
          };
        })()""" % limit
        value = self._evaluate(expression)
        if not isinstance(value, dict):
            raise BrowserAutomationError("Não foi possível interpretar o conteúdo da página.")
        return value
'''
s=s[:a]+replacement+s[b:]
p.write_text(s,encoding="utf-8")
print("BROWSER_SNAPSHOT_SELECTORS_OK")
