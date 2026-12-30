# -*- coding: utf-8 -*-
"""Çizgi Yapı site yönetim paneli (Flask). Tüm adresler /yonetim altındadır."""
import os, sys, time, hmac, secrets, traceback
from datetime import timedelta

from flask import Flask, request, session, jsonify, redirect, send_file, make_response, abort
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import safe_join

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import images as imgmod                                         # noqa: E402
from security import Security, AuthError                        # noqa: E402
from store import Store, PanelError, LANGS, LANG_NAMES, log     # noqa: E402

BASE = '/yonetim'
STATIC = os.path.join(HERE, 'static')
SESSION_MAX = 7 * 24 * 3600
PANEL_CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; connect-src 'self'; "
             "font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'")
PREVIEW_CSP = ("default-src 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
               "font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; connect-src 'none'; "
               "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
BANNER = ('<div style="position:fixed;z-index:2147483647;left:0;right:0;bottom:0;background:#b42318;color:#fff;'
          'font:600 14px/1.4 system-ui,sans-serif;padding:9px 14px;text-align:center;box-shadow:0 -2px 12px rgba(0,0,0,.25)">'
          'ÖNİZLEME — bu sayfa henüz yayında değil. Kapatıp panele dönebilirsiniz.</div>')


def create_app(cfg=None):
    cfg = dict(cfg or {})
    env = os.environ.get
    data_dir = cfg.get('DATA_DIR') or env('DATA_DIR', '/data')
    site_dir = cfg.get('SITE_DIR') or env('SITE_DIR', '/site')
    app_root = cfg.get('APP_ROOT') or env('APP_ROOT') or os.path.dirname(HERE)
    public_url = cfg.get('PUBLIC_URL') or env('PUBLIC_URL', 'https://cizgiyapisistemleri.com')
    insecure = cfg.get('INSECURE_COOKIES', env('PANEL_INSECURE_COOKIES') == '1')

    sec = Security(data_dir)
    store = Store(data_dir, site_dir, app_root, public_url)
    store.audit = sec.audit

    app = Flask(__name__, static_folder=None)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.secret_key = sec.secret_key()
    app.config.update(
        SESSION_COOKIE_NAME='cy_panel', SESSION_COOKIE_PATH=BASE, SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=not insecure, SESSION_COOKIE_SAMESITE='Lax',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12), MAX_CONTENT_LENGTH=imgmod.MAX_BYTES + 1024 * 1024,
        JSON_AS_ASCII=False, TESTING=bool(cfg.get('TESTING')))
    app.extensions['panel'] = {'store': store, 'sec': sec}

    # ------------------------------------------------------------------ açılış
    if env('PANEL_RESET_ADMIN') == '1' and not cfg.get('TESTING'):
        log('UYARI: PANEL_RESET_ADMIN=1 — yönetici hesabı silindi. Yeniden kurulumdan sonra bu ayarı KALDIRIN.')
        sec.reset_admin()
    if not cfg.get('SKIP_STARTUP'):
        store.startup()
    else:
        store.ensure_seeded()
    if not sec.has_admin():
        tok = sec.new_setup_token()
        log('KURULUM BAĞLANTISI (7 gün geçerli, tek kullanımlık): %s%s/kurulum?token=%s' % (public_url.rstrip('/'), BASE, tok))
    static_v = '%x' % int(max(os.path.getmtime(os.path.join(STATIC, f)) for f in os.listdir(STATIC)))

    # ------------------------------------------------------------------ yardımcılar
    def ip():
        return request.remote_addr or ''

    def current_user():
        u = session.get('u')
        if not u:
            return None
        if time.time() - float(session.get('iat', 0)) > SESSION_MAX:
            return None
        if sec.user_version(u) != session.get('sv'):
            return None
        return u

    public_origin = public_url.rstrip('/')

    def origin_ok():
        # Kendi adresimizden (istekteki ana makine ya da yapılandırılmış PUBLIC_URL) gelmeyen yazma isteği reddedilir.
        # PUBLIC_URL'nin de kabul edilmesi, proxy başlıkları (X-Forwarded-*) eksik/yanlış olsa bile paneli kilitlemez.
        host_url = request.host_url.rstrip('/')
        origin = request.headers.get('Origin')
        if origin:
            return origin in (host_url, public_origin)
        sfs = request.headers.get('Sec-Fetch-Site')
        if sfs:
            return sfs in ('same-origin', 'none')
        ref = request.headers.get('Referer', '')
        return ref.startswith(host_url + '/') or ref.startswith(public_origin + '/')

    def body():
        if request.content_length and request.content_length > 400_000:
            raise PanelError('İstek çok büyük.', 413)
        d = request.get_json(silent=True)
        if not isinstance(d, dict):
            raise PanelError('Geçersiz istek.')
        return d

    def ok(**kw):
        r = jsonify(dict(ok=True, **kw))
        return r

    # ------------------------------------------------------------------ istek öncesi denetimler
    PUBLIC_API = {'oturum', 'giris', 'kurulum'}

    @app.before_request
    def guard():
        p = request.path
        if not (p == BASE or p.startswith(BASE + '/')):
            abort(404)
        is_api = p.startswith(BASE + '/api/')
        name = p[len(BASE + '/api/'):] if is_api else ''
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            if not origin_ok():
                return jsonify(ok=False, error='İstek kaynağı doğrulanamadı.'), 403
            if is_api and name in ('giris', 'kurulum'):
                if request.headers.get('X-Panel') != '1':
                    return jsonify(ok=False, error='Geçersiz istek.'), 403
        needs_login = (is_api and name not in PUBLIC_API) or p.startswith(BASE + '/onizleme/')
        if needs_login:
            if not current_user():
                if is_api:
                    return jsonify(ok=False, error='Oturum süresi doldu. Lütfen yeniden giriş yapın.', login=True), 401
                return redirect(BASE + '/giris')
            if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                tok = request.headers.get('X-CSRF-Token', '')
                if not tok or not hmac.compare_digest(tok, str(session.get('csrf', ''))):
                    return jsonify(ok=False, error='Güvenlik anahtarı geçersiz. Sayfayı yenileyin.'), 403

    @app.after_request
    def headers(resp):
        h = resp.headers
        h.setdefault('X-Content-Type-Options', 'nosniff')
        h.setdefault('X-Frame-Options', 'DENY')
        h.setdefault('Referrer-Policy', 'no-referrer')
        h.setdefault('X-Robots-Tag', 'noindex, nofollow, noarchive')
        h.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        h.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
        h.setdefault('Content-Security-Policy', PANEL_CSP)
        if 'Cache-Control' not in h:
            h['Cache-Control'] = 'no-store'
        return resp

    # ------------------------------------------------------------------ hata işleyiciler
    @app.errorhandler(PanelError)
    def on_panel_error(e):
        r = jsonify(dict(ok=False, error=e.msg, **e.extra))
        r.status_code = e.status
        return r

    @app.errorhandler(AuthError)
    def on_auth_error(e):
        r = jsonify(ok=False, error=e.msg)
        r.status_code = e.status
        if e.retry_after:
            r.headers['Retry-After'] = str(e.retry_after)
        return r

    @app.errorhandler(413)
    def on_big(e):
        return jsonify(ok=False, error='Dosya çok büyük (en fazla 12 MB).'), 413

    @app.errorhandler(404)
    def on_404(e):
        if request.path.startswith(BASE + '/api/'):
            return jsonify(ok=False, error='Bulunamadı.'), 404
        return make_response('Bulunamadı', 404, {'Content-Type': 'text/plain; charset=utf-8'})

    @app.errorhandler(405)
    def on_405(e):
        return jsonify(ok=False, error='Bu yöntem desteklenmiyor.'), 405

    @app.errorhandler(Exception)
    def on_error(e):
        if getattr(e, 'code', None) and isinstance(getattr(e, 'code'), int) and e.code < 500:
            return jsonify(ok=False, error='Geçersiz istek.'), e.code
        log('HATA', request.method, request.path, ''.join(traceback.format_exception_only(type(e), e)).strip())
        traceback.print_exc()
        return jsonify(ok=False, error='Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.'), 500

    # ------------------------------------------------------------------ sayfalar
    def page(name, subst=None):
        with open(os.path.join(STATIC, name), encoding='utf-8') as f:
            s = f.read().replace('__V__', static_v)
        r = make_response(s)
        r.headers['Content-Type'] = 'text/html; charset=utf-8'
        r.headers['Cache-Control'] = 'no-store'
        return r

    @app.get(BASE)
    def r_root():
        return redirect(BASE + '/')

    @app.get(BASE + '/')
    def r_index():
        if not current_user():
            return redirect(BASE + '/giris')
        return page('index.html')

    @app.get(BASE + '/giris')
    def r_login():
        if current_user():
            return redirect(BASE + '/')
        return page('login.html')

    @app.get(BASE + '/kurulum')
    def r_setup():
        return page('setup.html')

    @app.get(BASE + '/saglik')
    def r_health():
        return jsonify(ok=True, live=store.current_id() is not None)

    @app.get(BASE + '/static/<path:p>')
    def r_static(p):
        f = safe_join(STATIC, p)
        if not f or not os.path.isfile(f) or p.endswith('.html'):
            abort(404)
        r = send_file(f, conditional=True, max_age=0)
        r.headers['Cache-Control'] = 'no-cache'
        return r

    @app.get(BASE + '/onizleme/<pid>/')
    @app.get(BASE + '/onizleme/<pid>/<path:p>')
    def r_preview(pid, p='index.html'):
        d = store.preview_dir(pid)
        if not d:
            abort(404)
        f = safe_join(d, p or 'index.html')
        if not f or not os.path.isfile(f):
            abort(404)
        if f.endswith('.html'):
            with open(f, encoding='utf-8') as fh:
                s = fh.read()
            s = s.replace('<body>', '<body>' + BANNER, 1)
            r = make_response(s)
            r.headers['Content-Type'] = 'text/html; charset=utf-8'
        else:
            r = send_file(f, conditional=False)
        r.headers['Content-Security-Policy'] = PREVIEW_CSP
        r.headers['Cache-Control'] = 'no-store'
        return r

    # ------------------------------------------------------------------ oturum
    @app.get(BASE + '/api/oturum')
    def a_session():
        u = current_user()
        return ok(auth=bool(u), user=u, csrf=session.get('csrf') if u else None, needs_setup=not sec.has_admin(),
                  langs=[{'code': l, 'name': LANG_NAMES[l], 'rtl': l == 'ar'} for l in LANGS])

    def start_session(u):
        session.clear()
        session['u'] = u
        session['sv'] = sec.user_version(u)
        session['iat'] = time.time()
        session['csrf'] = secrets.token_urlsafe(32)
        session.permanent = True

    @app.post(BASE + '/api/giris')
    def a_login():
        sec.check_rate(ip())
        d = body()
        u = sec.verify(d.get('username'), d.get('password'))
        if not u:
            sec.record_fail(ip())
            sec.audit(str(d.get('username'))[:32], 'giriş-başarısız', '', ip())
            time.sleep(0.7)
            raise AuthError('Kullanıcı adı ya da parola hatalı.', 401)
        sec.record_ok(ip())
        start_session(u)
        sec.audit(u, 'giriş', '', ip())
        return ok(user=u)

    @app.post(BASE + '/api/kurulum')
    def a_setup():
        sec.check_rate(ip())
        d = body()
        if sec.has_admin():
            raise AuthError('Yönetici hesabı zaten oluşturulmuş. Giriş yapın.', 409)
        if not sec.setup_token_ok(d.get('token')):
            sec.record_fail(ip())
            time.sleep(0.7)
            raise AuthError('Kurulum bağlantısı geçersiz ya da süresi dolmuş.', 403)
        u = sec.create_admin(d.get('username'), d.get('password'))
        sec.consume_setup_token()
        sec.record_ok(ip())
        start_session(u)
        sec.audit(u, 'kurulum', 'yönetici hesabı oluşturuldu', ip())
        return ok(user=u)

    @app.post(BASE + '/api/cikis')
    def a_logout():
        u = current_user()
        session.clear()
        if u:
            sec.audit(u, 'çıkış', '', ip())
        return ok()

    @app.post(BASE + '/api/cikis-hepsi')
    def a_logout_all():
        u = current_user()
        sec.logout_everywhere(u)
        session.clear()
        sec.audit(u, 'tüm-oturumları-kapat', '', ip())
        return ok()

    @app.post(BASE + '/api/sifre')
    def a_password():
        u = current_user()
        d = body()
        sv = sec.change_password(u, d.get('current'), d.get('new'))
        session['sv'] = sv                                   # bu oturum açık kalır, diğerleri kapanır
        sec.audit(u, 'parola-değişti', '', ip())
        return ok()

    # ------------------------------------------------------------------ içerik
    @app.get(BASE + '/api/ozet')
    def a_summary():
        return ok(**store.summary())

    @app.get(BASE + '/api/bolumler')
    def a_menu():
        menu, stale = store.menu()
        return ok(menu=menu, stale=stale)

    @app.get(BASE + '/api/bolum/<sid>')
    def a_section(sid):
        return ok(**store.section(sid, request.args.get('lang', 'tr')))

    @app.post(BASE + '/api/metin')
    def a_text():
        d = body()
        items = d.get('items')
        if items is None and 'ptr' in d:
            items = [{'ptr': d.get('ptr'), 'lang': d.get('lang'), 'value': d.get('value')}]
        return ok(**store.save_texts(items, current_user(), ip()))

    @app.post(BASE + '/api/metin/onayla')
    def a_confirm():
        d = body()
        return ok(**store.mark_current(d.get('lang'), d.get('ptrs'), d.get('section'), current_user(), ip()))

    @app.get(BASE + '/api/ara')
    def a_search():
        return ok(hits=store.search(request.args.get('q', '')))

    # ------------------------------------------------------------------ görseller
    @app.get(BASE + '/api/gorseller')
    def a_images():
        return ok(**store.image_list())

    @app.get(BASE + '/api/gorsel-dosya/<name>')
    def a_image_file(name):
        p = store.image_path(name)
        w = request.args.get('w', type=int)
        if w:
            p = store.thumb_path(name, min(max(w, 120), 1200))
        r = send_file(p, mimetype='image/jpeg', conditional=True, max_age=0)
        r.headers['Cache-Control'] = 'private, no-cache'
        return r

    @app.post(BASE + '/api/gorsel/<name>')
    def a_image_upload(name):
        ct = (request.mimetype or '').lower()
        if ct not in ('application/octet-stream', 'image/jpeg', 'image/png', 'image/webp'):
            raise PanelError('Geçersiz dosya türü.')
        fx, fy = request.args.get('fx', 0.5), request.args.get('fy', 0.5)
        res = store.set_image(name, request.get_data(cache=False), fx, fy, current_user(), ip())
        return ok(**res)

    @app.post(BASE + '/api/gorsel/<name>/ayar')
    def a_image_flag(name):
        d = body()
        store.set_image_flags(name=name, real=bool(d.get('real')), who=current_user(), ip=ip())
        return ok()

    @app.post(BASE + '/api/gorsel/<name>/sifirla')
    def a_image_reset(name):
        store.reset_image(name, current_user(), ip())
        return ok()

    @app.post(BASE + '/api/gorsel-etiket')
    def a_image_tags():
        d = body()
        store.set_image_flags(hide_all=bool(d.get('hide_all')), who=current_user(), ip=ip())
        return ok()

    # ------------------------------------------------------------------ projeler
    @app.get(BASE + '/api/projeler')
    def a_projects():
        return ok(**store.projects_view())

    @app.post(BASE + '/api/projeler')
    def a_project_create():
        d = body()
        return ok(**store.project_create(d.get('title'), current_user(), ip()))

    @app.post(BASE + '/api/projeler/sira')
    def a_projects_order():
        d = body()
        store.projects_reorder(d.get('order'), current_user(), ip())
        return ok()

    @app.post(BASE + '/api/proje/<int:pid>')
    def a_project_update(pid):
        d = body()
        store.project_update(pid, d.get('title'), current_user(), ip())
        return ok()

    @app.post(BASE + '/api/proje/<int:pid>/sil')
    def a_project_delete(pid):
        store.project_delete(pid, current_user(), ip())
        return ok()

    @app.post(BASE + '/api/proje/<int:pid>/foto')
    def a_photo_upload(pid):
        ct = (request.mimetype or '').lower()
        if ct not in ('application/octet-stream', 'image/jpeg', 'image/png', 'image/webp'):
            raise PanelError('Geçersiz dosya türü.')
        return ok(**store.photo_add(pid, request.get_data(cache=False), current_user(), ip()))

    @app.post(BASE + '/api/proje/<int:pid>/foto/<f>/sil')
    def a_photo_delete(pid, f):
        return ok(**store.photo_delete(pid, f, current_user(), ip()))

    @app.post(BASE + '/api/proje/<int:pid>/foto-sira')
    def a_photos_order(pid):
        d = body()
        store.photos_reorder(pid, d.get('order'), current_user(), ip())
        return ok()

    @app.get(BASE + '/api/proje-foto/<f>')
    def a_photo_file(f):
        p = store.photo_path(f, thumb=bool(request.args.get('t')))
        r = send_file(p, mimetype='image/jpeg', conditional=True, max_age=0)
        r.headers['Cache-Control'] = 'private, max-age=3600'      # dosya adı her yüklemede yenidir; değişmez
        return r

    # ------------------------------------------------------------------ ayarlar, yayın
    @app.get(BASE + '/api/ayarlar')
    def a_settings():
        return ok(**store.settings_view())

    @app.post(BASE + '/api/ayarlar')
    def a_settings_save():
        return ok(**store.save_settings(body(), current_user(), ip()))

    @app.post(BASE + '/api/onizle')
    def a_preview():
        r = store.make_preview(current_user(), ip())
        return ok(url='%s/onizleme/%s/' % (BASE, r['id']))

    @app.post(BASE + '/api/yayinla')
    def a_publish():
        d = body()
        r = store.publish(current_user(), str(d.get('note') or '')[:200], ip=ip())
        return ok(**r)

    @app.get(BASE + '/api/surumler')
    def a_releases():
        return ok(items=store.releases())

    @app.post(BASE + '/api/geri-al')
    def a_rollback():
        return ok(**store.rollback(body().get('id'), current_user(), ip()))

    @app.get(BASE + '/api/yedek')
    def a_backup():
        data = store.backup_zip()
        sec.audit(current_user(), 'yedek-indir', '', ip())
        r = make_response(data)
        r.headers['Content-Type'] = 'application/zip'
        r.headers['Content-Disposition'] = 'attachment; filename="cizgiyapi-yedek-%s.zip"' % time.strftime('%Y%m%d-%H%M', time.gmtime())
        return r

    @app.get(BASE + '/api/gunluk')
    def a_audit():
        return ok(items=sec.read_audit(100))

    return app
