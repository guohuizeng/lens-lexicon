/* 镜头词条 · 离线缓存
 *
 * 为什么要有它：
 *   GitHub Pages 在国内打开首页实测 5–12 秒（275KB，gzip 后 87KB，链路慢）。
 *   手机上每次点开都等十秒是不能忍的。装上 Service Worker 之后，
 *   第一次仍然慢，但资源落到本地，之后从主屏点开直接读缓存，接近瞬开，断网也能进界面。
 *
 * 策略：
 *   同源 GET → cache-first，命中立刻返回，同时后台静默拉新版写回缓存。
 *   跨域请求（硅基流动 / 阿里百炼 / dictionaryapi.dev）→ 一律放行，不缓存、不拦截。
 *
 * 改完 index.html 之后要做的：
 *   把下面的 VERSION 改一下（v1 → v2 …），浏览器才会认为 sw.js 变了、重新拉一遍 shell。
 */

const VERSION = 'v8';
const CACHE = 'lens-lexicon-' + VERSION;

const SHELL = [
  './',
  './index.html',
  './manifest.json',
  './icon.svg',
  './icon-180.png',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', function (e) {
  self.skipWaiting();
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return Promise.all(SHELL.map(function (u) {
        return c.add(new Request(u, { cache: 'reload' })).catch(function () {});
      }));
    })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) {
        return k.indexOf('lens-lexicon-') === 0 && k !== CACHE;
      }).map(function (k) {
        return caches.delete(k);
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener('message', function (e) {
  if (e.data && e.data.type === 'skipwaiting') self.skipWaiting();
});

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (err) { return; }
  if (url.origin !== self.location.origin) return;

  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then(function (hit) {
      const net = fetch(req).then(function (res) {
        if (res && res.status === 200 && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
        }
        return res;
      }).catch(function () {
        return hit;
      });
      return hit || net;
    })
  );
});