import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

# Fix path to import core
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from drivers.hasivo import HasivoDriver
from drivers.tplink import TplinkDriver


class TestHasivoDriver(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.driver = HasivoDriver("1.2.3.4", {"username": "u", "password": "p"})
        with open("tests/fixtures/hasivo_port.html") as f:
            self.html_content = f.read()

    @patch("drivers.hasivo.httpx.Client")
    async def test_get_ports(self, mock_client):
        # Mock Session
        mock_session = MagicMock()
        mock_client.return_value = mock_session
        self.driver.session = mock_session # Inject mock

        # Mock Login success
        mock_post = MagicMock()
        mock_post.status_code = 200
        mock_session.post.return_value = mock_post
        
        # Mock Port CGI response
        mock_get = MagicMock()
        mock_get.status_code = 200
        mock_get.text = self.html_content
        mock_session.get.return_value = mock_get
        
        # Mock Login Check (Not called if we cheat cookies, but just in case)
        
        def side_effect(*args, **kwargs):
            url = args[0]
            if "port.cgi" in url:
                m = MagicMock()
                m.status_code = 200
                m.text = self.html_content # Clean HTML from fixture
                return m
            if "pse_port" in url:
                 m = MagicMock()
                 m.status_code = 404 # Skip PoE for this test
                 return m
            return MagicMock(status_code=404)

        mock_session.get.side_effect = side_effect

        # Pre-login manually to skip loop
        self.driver.cookies = {"admin": "valid"}
        
        # Call the async wrapper
        ports = await self.driver.get_ports()
        
        self.assertEqual(len(ports), 3)
        
        p1 = ports[0]
        self.assertEqual(p1.id, "port-1")
        self.assertEqual(p1.type, "rj45")
        self.assertEqual(p1.speed, "2.5G")
        
        p5 = ports[2]
        self.assertEqual(p5.id, "port-5")
        self.assertEqual(p5.type, "sfp")
        self.assertEqual(p5.speed, "10G")

class TestTplinkDriver(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.driver = TplinkDriver("1.2.3.4", {"username": "u", "password": "p"})
        with open("tests/fixtures/tplink_output.json") as f:
            self.json_content = f.read()

    @patch("asyncio.create_subprocess_exec")
    async def test_get_ports(self, mock_exec):
        # Mock Process
        mock_proc = AsyncMock()
        mock_proc.returncode = 0
        mock_proc.communicate.return_value = (self.json_content.encode(), b"")
        
        mock_exec.return_value = mock_proc
        
        ports = await self.driver.get_ports()
        
        # Assertions
        self.assertEqual(len(ports), 8)
        
        p1 = ports[0]
        self.assertEqual(p1.id, "port-1")
        self.assertEqual(p1.name, "Port 1")
        self.assertEqual(p1.status, "down")
        
        p2 = ports[1]
        self.assertEqual(p2.id, "port-2")
        self.assertEqual(p2.status, "up")
        self.assertEqual(p2.speed, "1G")

if __name__ == '__main__':
    unittest.main()
