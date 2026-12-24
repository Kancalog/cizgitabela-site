# -*- coding: utf-8 -*-
"""deploy/compose.tpl.yml + deploy/bootstrap.py + deploy/nginx.conf  →  deploy/docker-compose.yml
(Docker Manager'a satır içi verilebilir; sınır 8192 karakter, yorum satırları atılır.)"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(*p):
    with open(os.path.join(ROOT, *p), encoding='utf-8') as f:
        return f.read()


def indent(txt, n):
    pad = ' ' * n
    return '\n'.join((pad + l) if l.strip() else '' for l in txt.rstrip('\n').split('\n'))


def render(strip_comments=False):
    tpl = rd('deploy', 'compose.tpl.yml')
    boot = rd('deploy', 'bootstrap.py')
    if '$' in boot:
        sys.exit('bootstrap.py içinde $ olmamalı (compose değişken ayrıştırması)')
    ng = rd('deploy', 'nginx.conf').replace('$', '$$')
    if strip_comments:
        ng = '\n'.join(l for l in ng.split('\n') if not l.strip().startswith('#'))
        ng = re.sub(r'\n{2,}', '\n', ng)
        tpl = '\n'.join(l for l in tpl.split('\n') if not l.lstrip().startswith('#'))
    out = tpl.replace('@@BOOTSTRAP@@', indent(boot, 8)).replace('@@NGINX@@', indent(ng, 8))
    return out.rstrip('\n') + '\n'


if __name__ == '__main__':
    full = render()
    with open(os.path.join(ROOT, 'deploy', 'docker-compose.yml'), 'w', encoding='utf-8') as f:
        f.write(full)
    lean = render(strip_comments=True)
    with open(os.path.join(ROOT, 'deploy', 'docker-compose.inline.yml'), 'w', encoding='utf-8') as f:
        f.write(lean)
    print('docker-compose.yml %d karakter; inline sürüm %d karakter (sınır 8192)' % (len(full), len(lean)))
