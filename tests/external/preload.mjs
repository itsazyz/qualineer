// Lets the external tests run against a protected preview deployment instead of production.
// Usage: PREVIEW_URL=https://<preview>.vercel.app SHARE_URL='<url with _vercel_share=...>' node --import ./preload.mjs <script>
// Every request to qualineer54.vercel.app is sent to PREVIEW_URL with the preview's access cookie.
const preview = process.env.PREVIEW_URL ? new URL(process.env.PREVIEW_URL) : null;
let cookie = '';
const realFetch = globalThis.fetch;
if (preview && process.env.SHARE_URL) {
  const r = await realFetch(process.env.SHARE_URL, { redirect: 'manual' });
  const set = r.headers.getSetCookie ? r.headers.getSetCookie() : [r.headers.get('set-cookie') || ''];
  cookie = set.map((c) => c.split(';')[0]).filter(Boolean).join('; ');
  if (!cookie) console.error('preload: no access cookie received (status ' + r.status + ')');
}
if (preview) {
  globalThis.fetch = (input, init = {}) => {
    let url = typeof input === 'string' ? input : input.url;
    url = url.replace('https://qualineer54.vercel.app', preview.origin);
    const headers = new Headers(init.headers || {});
    if (cookie && url.startsWith(preview.origin)) headers.set('Cookie', cookie);
    return realFetch(url, { ...init, headers });
  };
}
