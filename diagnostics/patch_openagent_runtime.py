from pathlib import Path
p=Path(r"C:\JARVIS\agents\open-agent\apps\cli\src\runtime.ts")
s=p.read_text(encoding="utf-8")
old='''      disposeBrowserTools = await mountBrowserUseTools(tools, {
        profileDir: config.browser.profileDir,
        keepProfile: config.browser.keepProfile,
        allowEnv: config.browser.allowEnv,
      })
'''
new='''      disposeBrowserTools = await mountBrowserUseTools(tools, {
        // JARVIS pins the supported local MCP entrypoint; the upstream default
        // still points at the deprecated python -m browser_use.mcp command.
        command: process.env.BROWSER_USE_COMMAND || undefined,
        args: ['--cli-mcp'],
        env: process.env.BU_CDP_URL ? { BU_CDP_URL: process.env.BU_CDP_URL } : undefined,
        profileDir: config.browser.profileDir,
        keepProfile: config.browser.keepProfile,
        allowEnv: config.browser.allowEnv,
        liveView: false,
      })
'''
if old not in s: raise SystemExit("Browser Use mount block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("PATCHED_OPENAGENT_BROWSER_MCP")
