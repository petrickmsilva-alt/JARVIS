from pathlib import Path
p=Path(r"C:\JARVIS\tests\unit\test_voice_integration.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''        worker.engine.ask.return_value = "Olá, Diretor."
        result = worker._handle_command("Quem sou eu?")
        worker.engine.ask.assert_called_once_with(
            "Quem sou eu?",
            conversation_history=[{"role": "user", "content": "Meu nome é Diretor"}],
        )
''','''        worker.engine.act.return_value = "Olá, Diretor."
        result = worker._handle_command("Quem sou eu?")
        worker.engine.act.assert_called_once_with(
            "Quem sou eu?",
            conversation_history=[{"role": "user", "content": "Meu nome é Diretor"}],
            runtime=worker.agent_runtime,
        )
''')
p.write_text(s,encoding="utf-8")
print("VOICE_AGENT_TEST_UPDATED")
