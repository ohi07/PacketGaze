"""Optional local roles. Enable all three secrets together."""

import base64
import binascii
import hmac
import os
from urllib.parse import urlsplit


class Access:
    def __init__(self, app):
        self.app = app
        self.keys = {
            role: os.getenv("PG_" + role.upper())
            for role in ("viewer", "operator", "sensor")
        }
        self.enabled = any(self.keys.values())
        if self.enabled and (
            not all(self.keys.values()) or len(set(self.keys.values())) != 3
        ):
            raise RuntimeError(
                "Configure distinct PG_VIEWER, PG_OPERATOR and PG_SENSOR passwords"
            )

    def role(self, headers):
        try:
            scheme, data = headers.get(b"authorization", b"").split(b" ", 1)
            if scheme.lower() != b"basic":
                return None
            user, password = base64.b64decode(data, validate=True).split(b":", 1)
            role = user.decode("ascii")
            if role in self.keys and hmac.compare_digest(
                password, self.keys[role].encode()
            ):
                return role
        except (ValueError, binascii.Error):
            return None

    async def __call__(self, scope, receive, send):
        kind = scope["type"]
        path = scope.get("path", "")
        if not self.enabled or kind not in ("http", "websocket") or path == "/health":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        role = self.role(headers)
        origin = headers.get(b"origin")
        if origin and (kind == "websocket" or scope.get("method") == "POST"):
            try:
                if urlsplit(origin).netloc != headers.get(b"host"):
                    role = None
            except ValueError:
                role = None
        if kind == "websocket":
            if role not in ("viewer", "operator"):
                await send({"type": "websocket.close", "code": 1008})
                return
        else:
            allowed = {"/ingest": {"sensor"}, "/threshold": {"operator"}}.get(
                path, {"viewer", "operator"}
            )
            if role not in allowed:
                await send(
                    {
                        "type": "http.response.start",
                        "status": 403 if role else 401,
                        "headers": []
                        if role
                        else [(b"www-authenticate", b'Basic realm="PacketGaze"')],
                    }
                )
                await send({"type": "http.response.body", "body": b"Access denied"})
                return
        return await self.app(scope, receive, send)
