# -*- coding: utf-8 -*-
"""Üretim girişi: waitress ile paneli başlatır (Traefik arkasında, 8000 numaralı kapı)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def serve_options():
    """waitress ayarları (üretimde ve testte aynı).
    Panel Traefik arkasında çalışır; X-Forwarded-* başlıkları (https, alan adı, gerçek istemci IP'si) uygulamadaki
    ProxyFix'e ulaşmalıdır. waitress 3 bu başlıkları varsayılan olarak SİLER; bu yüzden clear_untrusted_proxy_headers=False.
    8000 numaralı kapı yalnızca kap ağında açıktır (expose), internetten doğrudan erişilemez."""
    return dict(threads=4, ident='panel', max_request_body_size=15 * 1024 * 1024, channel_timeout=120,
                connection_limit=200, clear_untrusted_proxy_headers=False)


def main():
    os.umask(0o022)                                   # yayın dosyalarını nginx (başka kullanıcı) okuyacak
    from waitress import serve
    from app import create_app
    app = create_app()
    port = int(os.environ.get('PORT', '8000'))
    print('[panel] dinleniyor :%d' % port, flush=True)
    serve(app, host=os.environ.get('HOST', '0.0.0.0'), port=port, **serve_options())


if __name__ == '__main__':
    main()
