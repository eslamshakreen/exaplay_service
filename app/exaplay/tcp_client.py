from __future__ import annotations

import asyncio
import contextlib
from typing import Final

from .exceptions import BadGateway, GatewayTimeout

CR: Final[bytes] = b"\r"
CRLF: Final[bytes] = b"\r\n"

class ExaPlayTCPClient:
    """Async TCP client for ExaPlay with query/action helpers."""

    def __init__(self, host: str, port: int, timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout

    async def _open(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), timeout=self.timeout
            )
        except asyncio.TimeoutError as exc:
            raise GatewayTimeout("TCP connect timeout") from exc
        except OSError as exc:
            raise BadGateway(f"TCP connect error: {exc}") from exc
        return reader, writer

    async def _read_reply(self, reader: asyncio.StreamReader, timeout: float) -> bytes:
        # بعض البِلْدات ترجع CRLF، وبعضها CR فقط.
        try:
            data = await asyncio.wait_for(reader.readuntil(CR), timeout=timeout)
        except asyncio.IncompleteReadError as exc:
            data = exc.partial or b""
        except asyncio.LimitOverrunError:
            data = await asyncio.wait_for(reader.readline(), timeout=timeout)
        return data

    def _strip_line(self, data: bytes) -> str:
        if data.endswith(CRLF):
            data = data[:-2]
        elif data.endswith(CR):
            data = data[:-1]
        return data.decode("utf-8", errors="ignore")

    async def _close(self, writer: asyncio.StreamWriter) -> None:
        writer.close()
        with contextlib.suppress(Exception):
            await writer.wait_closed()

    async def _hello(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """أرسل hello كتهيئة سريعة؛ تجاهل الأخطاء/التأخير."""
        try:
            writer.write(b"hello" + CR)
            await writer.drain()
            # أعطِ وقتًا قصيرًا جدًا لقراءة 'hallo' ثم تجاهل
            with contextlib.suppress(Exception):
                await asyncio.wait_for(self._read_reply(reader, 0.4), timeout=0.4)
        except Exception:
            # تجاهل؛ الهدف فقط "إيقاظ" الجلسة عند بعض الإصدارات
            pass

    async def send_query(self, line: str) -> str:
        """أوامر تنتظر ردًا مؤكدًا (مثل get:status, get:vol, get:ver)."""
        try:
            reader, writer = await self._open()
            await self._hello(reader, writer)
            writer.write(line.encode("utf-8") + CR)
            await writer.drain()
            data = await self._read_reply(reader, self.timeout)
        except asyncio.TimeoutError as exc:
            raise GatewayTimeout("TCP read timeout") from exc
        except OSError as exc:
            raise BadGateway(f"TCP error: {exc}") from exc
        finally:
            with contextlib.suppress(Exception):
                await self._close(writer)
        return self._strip_line(data)

    async def send_action(self, line: str) -> str:
        """أوامر قد لا تُعيد ردًا (play/stop/pause/set:*). نعتبر نجاحًا إذا لم يصل رد خلال ~0.25s."""
        try:
            reader, writer = await self._open()
            await self._hello(reader, writer)
            writer.write(line.encode("utf-8") + CR)
            await writer.drain()
            # حاول التقاط رد سريع إن وُجد
            try:
                data = await asyncio.wait_for(self._read_reply(reader, 0.25), timeout=0.25)
                reply = self._strip_line(data) or "OK"
            except asyncio.TimeoutError:
                reply = "OK"  # لا رد = نجاح لدى بعض الإصدارات
        except OSError as exc:
            raise BadGateway(f"TCP error: {exc}") from exc
        finally:
            with contextlib.suppress(Exception):
                await self._close(writer)
        return reply

    # لأغراض /exaplay/command (نريد الرد الحقيقي دومًا)
    async def send_command(self, command: str) -> str:
        return await self.send_query(command)
