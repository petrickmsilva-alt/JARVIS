from pathlib import Path
p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''          const selectorFor = (el, tag, index) => {
            if (el.id) return '#' + CSS.escape(el.id);
            const name = el.getAttribute('name');
            if (name) return tag + '[name=' + JSON.stringify(name) + ']';
            const aria = el.getAttribute('aria-label');
            if (aria) return tag + '[aria-label=' + JSON.stringify(aria) + ']';
            return tag + ':nth-of-type(' + (index + 1) + ')';
          };
          const links = Array.from(document.querySelectorAll('a[href]')).slice(0,80).map((a,i) => ({
            selector: selectorFor(a, 'a', i),
''','''          const links = Array.from(document.querySelectorAll('a[href]')).slice(0,80).map((a,i) => {
            a.setAttribute('data-jarvis-link-index', String(i));
            return {
            selector: '[data-jarvis-link-index="' + i + '"]',
''')
s=s.replace('''            href: a.href
          }));
          const buttons = Array.from(document.querySelectorAll('button,input[type=button],input[type=submit]')).slice(0,60).map((b,i) => ({
            selector: selectorFor(b, b.tagName.toLowerCase(), i),
''','''            href: a.href
          }; });
          const buttons = Array.from(document.querySelectorAll('button,input[type=button],input[type=submit]')).slice(0,60).map((b,i) => {
            b.setAttribute('data-jarvis-button-index', String(i));
            return {
            selector: '[data-jarvis-button-index="' + i + '"]',
''')
s=s.replace('''            disabled: !!b.disabled
          }));
          const fields = Array.from(document.querySelectorAll('input:not([type=password]):not([type=hidden]):not([type=file]),textarea,[contenteditable=true]')).slice(0,50).map((el,i) => ({
            selector: selectorFor(el, el.tagName.toLowerCase(), i),
''','''            disabled: !!b.disabled
          }; });
          const fields = Array.from(document.querySelectorAll('input:not([type=password]):not([type=hidden]):not([type=file]),textarea,[contenteditable=true]')).slice(0,50).map((el,i) => {
            el.setAttribute('data-jarvis-field-index', String(i));
            return {
            selector: '[data-jarvis-field-index="' + i + '"]',
''')
s=s.replace('''            label: el.getAttribute('aria-label') || ''
          }));
          return {
''','''            label: el.getAttribute('aria-label') || ''
          }; });
          return {
''')
# Strengthen sensitive form-field detection.
s=s.replace("""          const type = (el.getAttribute('type') || '').toLowerCase();
          if (type === 'password' || type === 'file' || type === 'hidden') return {ok:false, reason:'restricted'};
""","""          const type = (el.getAttribute('type') || '').toLowerCase();
          const identity = [el.name, el.id, el.placeholder, el.getAttribute('aria-label')].join(' ').toLowerCase();
          if (type === 'password' || type === 'file' || type === 'hidden' || /(password|passcode|card|cvv|cvc|security|bank|account|token|otp|verification|pin)/.test(identity)) return {ok:false, reason:'restricted'};
""")
p.write_text(s,encoding="utf-8")
print("UNIQUE_BROWSER_SELECTORS_OK")
