import { BrowserUseTools } from '../packages/tools-browser/src/browser-use.ts'

const browser = new BrowserUseTools({
  command: 'C:\\JARVIS\\agents\\browser-use\\.venv\\Scripts\\browser-use.exe',
  args: ['--cli-mcp'],
  env: { BU_CDP_URL: 'http://127.0.0.1:9222' },
  profileDir: 'C:\\JARVIS\\agents\\browser-use\\profile',
  keepProfile: true,
  liveView: false,
})

try {
  await browser.connect()
  const tools = await browser.tools()
  const exec = tools.find((tool) => tool.name === 'browser_exec')
  if (!exec) throw new Error('browser_exec tool was not exposed')
  const result = await exec.execute({
    code: `new_tab('https://github.com/browser-use/browser-use')
wait_for_load()
print(page_info())`,
  }, {})
  console.log('BROWSER_NAVIGATION_RESULT', JSON.stringify(result))
} finally {
  browser.close()
}
