import unittest

from automation.browser.chrome_cdp import (
    ApprovalRequired,
    BrowserAutomationError,
    ChromeCDP,
    SENSITIVE_ACTION,
    validate_web_url,
)
from automation.windows.desktop import KEY_COMBINATIONS, WindowsDesktop


class BrowserSafetyTests(unittest.TestCase):
    def test_accepts_http_and_https_urls(self):
        self.assertEqual(validate_web_url("https://example.com"), "https://example.com")
        self.assertEqual(validate_web_url("http://127.0.0.1:8080/path"), "http://127.0.0.1:8080/path")

    def test_rejects_non_web_schemes(self):
        for url in ("file:///C:/secret.txt", "javascript:alert(1)", "data:text/html,test", "ftp://example.com"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_web_url(url)

    def test_rejects_embedded_credentials(self):
        with self.assertRaises(ValueError):
            validate_web_url("https://user:password@example.com")

    def test_browser_uses_dedicated_profile(self):
        browser = ChromeCDP()
        self.assertIn("JARVIS", str(browser.profile_dir))
        self.assertEqual(browser.port, 9222)

    def test_sensitive_action_vocabulary_is_present(self):
        self.assertIn("comprar", SENSITIVE_ACTION)
        self.assertIn("pagar", SENSITIVE_ACTION)
        self.assertIn("enviar", SENSITIVE_ACTION)


class DesktopSafetyTests(unittest.TestCase):
    def test_only_explicit_key_combinations_are_allowed(self):
        self.assertIn("ctrl+l", KEY_COMBINATIONS)
        self.assertIn("alt+f4", KEY_COMBINATIONS)
        self.assertNotIn("format c:", KEY_COMBINATIONS)
        self.assertNotIn("win+e", KEY_COMBINATIONS)

    def test_empty_window_query_is_rejected(self):
        with self.assertRaises(ValueError):
            WindowsDesktop().focus_window("")


if __name__ == "__main__":
    unittest.main()
