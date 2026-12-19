from pathlib import Path
p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''        self.profile_dir = (
            Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
            / "JARVIS" / "ChromeProfile"
        )
''','''        # This is the already validated Browser Use profile directory.
        # CDP attaches to JARVIS's isolated Chrome; this profile is never the
        # user's everyday Chrome profile.
        self.profile_dir = self.root.parent / "browser-use" / "profile"
''')
s=s.replace('''                "BU_CDP_URL": "http://127.0.0.1:9222",
''','''                "BU_CDP_URL": "http://127.0.0.1:9222",
                "BU_NAME": "jarvis-local",
''')
p.write_text(s,encoding="utf-8")
print("ALIGNED_BROWSER_PROFILE_AND_DAEMON_NAME")
