from pathlib import Path

p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
old='''        except subprocess.TimeoutExpired as exc:
            raise TimeoutError("A tarefa do subagente excedeu o limite de 150 segundos.") from exc
'''
new='''        except subprocess.TimeoutExpired as exc:
            def partial_text(value: object) -> str:
                if isinstance(value, bytes):
                    decoded = value.decode("utf-8", errors="replace")
                else:
                    decoded = str(value or "")
                return redact_sensitive_text(decoded).strip()[-3000:]

            stdout_tail = partial_text(exc.stdout)
            stderr_tail = partial_text(exc.stderr)
            diagnostics = "\\\\n".join(
                part for part in (
                    ("stdout parcial: " + stdout_tail) if stdout_tail else "",
                    ("stderr parcial: " + stderr_tail) if stderr_tail else "",
                ) if part
            )
            message = "A tarefa do subagente excedeu o limite de 150 segundos."
            if diagnostics:
                message += " Diagnóstico parcial (redigido): " + diagnostics
            raise TimeoutError(message) from exc
'''
if old not in s: raise SystemExit("Timeout handler not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\agents\open-agent\apps\cli\src\runtime.ts")
s=p.read_text(encoding="utf-8")
if "maxLoopCount: 6" not in s: raise SystemExit("Expected bounded maxLoopCount setting not found")
s=s.replace("maxLoopCount: 6", "maxLoopCount: 3", 1)
p.write_text(s,encoding="utf-8")
print("ADDED_REDACTED_TIMEOUT_DIAGNOSTICS_AND_REDUCED_UI_TARS_LOOP_LIMIT")
