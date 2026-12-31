"""Tests isolés du garde HTTP RGB, sans MLT, WebView2 ni base."""
import unittest
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from email.message import Message
from types import SimpleNamespace
from unittest.mock import Mock

from ai_studio.studio import rgb_keepalive as rgb


class RGBKeepaliveTest(unittest.TestCase):
    def handler(self):
        headers=Message()
        headers["Content-Length"]="42"
        return SimpleNamespace(
            server=SimpleNamespace(native_rgb_keepalive=True,
                native_rgb_keepalive_stats={"persistent_responses":0,"reused_responses":0}),
            command="POST", request_version="HTTP/1.1", protocol_version="HTTP/1.0",
            path="/api/studio-edit/native-monitor/sid/sample",
            headers=headers, connection=Mock(), close_connection=True)

    def test_success_and_reuse(self):
        h=self.handler()
        for _ in range(2):
            h.close_connection=True
            with rgb.sample_keepalive(h,True,"sid"):
                self.assertEqual(h.protocol_version,"HTTP/1.1")
                self.assertTrue(h.close_connection)
            self.assertFalse(h.close_connection)
            self.assertEqual(h.protocol_version,"HTTP/1.0")
        h.connection.settimeout.assert_called_with(3)
        self.assertEqual(h.server.native_rgb_keepalive_stats,
                         {"persistent_responses":2,"reused_responses":1})

    def test_disabled_or_unsampled(self):
        h=self.handler()
        self.assertFalse(rgb.eligible(h,False,"sid"))
        h.server.native_rgb_keepalive=False
        self.assertFalse(rgb.eligible(h,True,"sid"))
        with rgb.sample_keepalive(h,True,"sid"):
            self.assertEqual(h.protocol_version,"HTTP/1.0")
        self.assertTrue(h.close_connection)
        h.connection.settimeout.assert_not_called()

    def test_bad_framing_or_connection(self):
        for name,value in (("Connection","close"),("Connection","keep-alive, close"),
                           ("Content-Length","42"),("Transfer-Encoding",""),
                           ("Expect","100-continue"),("Upgrade","websocket"),
                           ("Proxy-Connection","keep-alive")):
            with self.subTest(name=name,value=value):
                h=self.handler()
                h.headers[name]=value
                self.assertFalse(rgb.eligible(h,True,"sid"))

    def test_scope_and_cap(self):
        for name,value in (("path","/api/studio-edit/native-monitor/sid/sample?x=1"),
                           ("command","GET"),("request_version","HTTP/1.0"),
                           ("_rgb_responses",rgb.MAX_RESPONSES-1)):
            with self.subTest(name=name):
                h=self.handler()
                setattr(h,name,value)
                self.assertFalse(rgb.eligible(h,True,"sid"))

    def test_failed_write_or_timeout_closes(self):
        for write_fails in (True,False):
            with self.subTest(write_fails=write_fails):
                h=self.handler()
                if not write_fails:
                    h.connection.settimeout.side_effect=OSError("socket")
                with self.assertRaises(OSError):
                    with rgb.sample_keepalive(h,True,"sid"):
                        if write_fails:
                            raise OSError("write")
                self.assertTrue(h.close_connection)
                self.assertEqual(h.protocol_version,"HTTP/1.0")
                self.assertEqual(h.server.native_rgb_keepalive_stats["persistent_responses"],0)


class RGBKeepaliveSocketTest(unittest.TestCase):
    def test_real_http_reuse_and_close(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                with rgb.sample_keepalive(self,True,"sid"):
                    self.send_response(200)
                    if self.protocol_version=="HTTP/1.1":
                        self.send_header("Connection","keep-alive")
                        self.close_connection=True
                    self.send_header("Content-Length","3")
                    self.end_headers()
                    self.wfile.write(b"rgb")
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length","0")
                self.end_headers()
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        server.native_rgb_keepalive=True
        server.native_rgb_keepalive_stats={"persistent_responses":0,"reused_responses":0}
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join,5)
        self.addCleanup(server.shutdown)
        self.addCleanup(conn.close)
        for i in range(2):
            conn.request("POST","/api/studio-edit/native-monitor/sid/sample",b"{}")
            response=conn.getresponse()
            self.assertEqual(response.version,11)
            self.assertEqual(response.read(),b"rgb")
            self.assertIsNotNone(conn.sock)
            if i==0:
                sock=conn.sock
            else:
                self.assertIs(conn.sock,sock)
        conn.request("GET","/other")
        response=conn.getresponse()
        self.assertEqual(response.version,10)
        response.read()
        self.assertIsNone(conn.sock)
        self.assertEqual(server.native_rgb_keepalive_stats,
                         {"persistent_responses":2,"reused_responses":1})


if __name__=="__main__":
    unittest.main()
