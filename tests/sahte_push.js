// Testte dış ağa çıkmadan bildirim isteğini yakalar ve imzayı doğrular.
const crypto = require('node:crypto');
globalThis.fetch = async (u, o) => {
  const [, t, k] = o.headers.Authorization.match(/^vapid t=(.+), k=(.+)$/), [h, p, s] = t.split('.'), b = Buffer.from(k, 'base64url');
  const key = crypto.createPublicKey({ format: 'jwk', key: { kty: 'EC', crv: 'P-256', x: b.subarray(1, 33).toString('base64url'), y: b.subarray(33).toString('base64url') } });
  console.log('PUSH', new URL(u).hostname, crypto.verify('sha256', Buffer.from(h + '.' + p), { key, dsaEncoding: 'ieee-p1363' }, Buffer.from(s, 'base64url')), JSON.parse(Buffer.from(p, 'base64url')).aud, o.body === undefined);
  return { ok: true, status: 201 };
};
