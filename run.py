#!/usr/bin/env python3
"""Uygulamayı waitress ile çalıştırır. HOST/PORT ortam değişkenleriyle ayarlanır."""
import os
import threading

from waitress import serve

import app

threading.Thread(target=app._keepalive, daemon=True).start()
serve(app.app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5055")), threads=4,
      trusted_proxy="*", trusted_proxy_headers={"x-forwarded-proto", "x-forwarded-host", "x-forwarded-for"})
