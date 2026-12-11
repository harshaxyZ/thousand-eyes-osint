"""HTTP layer: one pooled async client, per-host politeness, sqlite cache."""

from __future__ import annotations

import asyncio
import json
import os
import random
import sqlite3
import time
from typing import Any

import httpx

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")
GLOBAL_LIMIT = int(os.environ.get("TE_GLOBAL_LIMIT", "64"))
PER_HOST_LIMIT = 2


class Cache:
    def __init__(self, path: str = "", ttl: int = 86400):
        self.path = path or os.environ.get("TE_CACHE") or os.path.join(os.path.expanduser("~"), ".thousand-eyes", "cache.sqlite")
        self.ttl = ttl
        self._con = None

    def _conn(self):
        if self._con is not None:
            return self._con
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            self._con = sqlite3.connect(self.path, check_same_thread=False)
            self._con.execute("CREATE TABLE IF NOT EXISTS c (k TEXT PRIMARY KEY, ts REAL, body TEXT)")
            self._con.commit()
        except Exception:
            self._con = None
        return self._con

    def get(self, key: str):
        c = self._conn()
        if not c:
            return None
        try:
            row = c.execute("SELECT ts, body FROM c WHERE k=?", (key,)).fetchone()
            if row and time.time() - row[0] < self.ttl:
                return row[1]
        except Exception:
            pass
        return None

    def put(self, key: str, body: str) -> None:
        c = self._conn()
        if not c:
            return
        try:
            c.execute("INSERT OR REPLACE INTO c VALUES (?,?,?)", (key, time.time(), body[:200000]))
            c.commit()
        except Exception:
            pass


class Client:
    def __init__(self, timeout: float = 12.0, cache=None, url_log: str = "", tor: str = ""):
        self.timeout = timeout
        self.cache = cache or Cache()
        self.url_log = url_log
        self.tor = tor
        self.n_requests = 0
        self.n_cached = 0
        self.n_errors = 0
        self._host_sem: dict = {}
        self._global = asyncio.Semaphore(GLOBAL_LIMIT)
        self._client = None

    async def __aenter__(self):
        kw: dict = dict(timeout=httpx.Timeout(self.timeout), follow_redirects=True,
                        headers={"User-Agent": UA, "Accept-Language": "en;q=0.9,*;q=0.5"},
                        limits=httpx.Limits(max_connections=GLOBAL_LIMIT, max_keepalive_connections=32))
        if self.tor:
            kw["proxy"] = self.tor
        try:
            self._client = httpx.AsyncClient(http2=True, **kw)
        except Exception:
            self._client = httpx.AsyncClient(**kw)
        return self

    async def __aexit__(self, *exc):
        if self._client:
            await self._client.aclose()

    def _sem(self, host: str):
        if host not in self._host_sem:
            self._host_sem[host] = asyncio.Semaphore(PER_HOST_LIMIT)
        return self._host_sem[host]

    async def get(self, url: str, *, params=None, headers=None, json_body=None,
                  method: str = "GET", cache: bool = True, timeout=None):
        key = method + " " + url + " " + json.dumps(params or {}, sort_keys=True)
        if self.url_log:
            try:
                with open(self.url_log, "a", encoding="utf-8") as f:
                    f.write(time.strftime("%Y-%m-%dT%H:%M:%S") + " " + method + " " + url + " " + str(params or "") + "\n")
            except Exception:
                pass
        if cache:
            hit = self.cache.get(key)
            if hit is not None:
                self.n_cached += 1
                return httpx.Response(200, text=hit, request=httpx.Request(method, url))
        host = httpx.URL(url).host or "?"
        last = None
        # One call, one wall-clock budget: the retry used to restart the full timeout, so a
        # request that hung once ran for twice its timeout and a sweep waiting on it blew
        # past its own deadline. Measured on wmn: 8 requests held the gather open 9s after
        # the deadline and the run kept none of the 10 profiles it had found.
        budget = float(timeout or self.timeout)
        hard = time.time() + budget
        for attempt in range(2):
            left = hard - time.time()
            if left <= 0.3:
                break
            try:
                async with self._global:
                    async with self._sem(host):
                        self.n_requests += 1
                        # httpx's own timeout is per socket operation, so a server that
                        # drips a body (or holds an HTTP/2 stream open) can outlive it
                        # indefinitely. Measured: eight such streams held a sweep open past
                        # its deadline and the run threw away everything it had collected.
                        # wait_for bounds the whole exchange, not one read.
                        tmo = min(budget, max(0.4, hard - time.time()))
                        resp = await asyncio.wait_for(
                            self._client.request(method, url, params=params,
                                                 headers=headers, json=json_body,
                                                 timeout=tmo), timeout=tmo + 0.5)
                if cache and resp.status_code == 200 and len(resp.content) < 200000:
                    self.cache.put(key, resp.text)
                return resp
            except Exception as exc:
                last = exc
                self.n_errors += 1
                pause = 0.4 + random.random() * 0.8 + attempt * 1.5
                if time.time() + pause >= hard:
                    break
                await asyncio.sleep(pause)
        raise last if last else RuntimeError("request failed")

    async def get_json(self, url: str, **kw):
        r = await self.get(url, **kw)
        try:
            return r.json()
        except Exception:
            return None

    async def get_text(self, url: str, **kw) -> str:
        r = await self.get(url, **kw)
        return r.text

    async def post_json(self, url: str, json_data=None, **kw):
        r = await self.get(url, json_body=json_data, method="POST", cache=False, **kw)
        try:
            return r.json()
        except Exception:
            return None


def describe(exc: Exception) -> str:
    name = type(exc).__name__
    msg = str(exc).strip().split("\n")[0][:160]
    return (name + ": " + msg) if msg else name
