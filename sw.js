/* 镜头词条 · 离线缓存
 *
 * 为什么要有它：
 *   GitHub Pages 在国内打开首页实测 5–12 秒（275KB，gzip 后 87KB，链路慢）。
 *   手机上每次点开都等十秒是不能忍的。装上 Service Worker 之后，
 *   第一次仍然慢，但资源落到本地，之后从主屏点开直接读缓存，接近瞬开，断网也能进界面。
 *
 * 策略：
 *   文档（导航请求 / index.html）→ network-first：先要新版，2.5 秒没回来才吃缓存。
 *     早期这里是 cache-first，结果是"改了代码手机上还是旧的"，得刷两次才生效，
 *     对一个自己要天天改的东西来说太蠢了。
 *   图标等静态资源 → cache-first，它们不常变。
 *   跨域请求（硅基流动 / 阿里百炼 / dictionaryapi.dev）→ 一律放行，不缓存、不拦截。
 *
 * 改完 index.html 之后要做的：
 *   把下面的 VERSION 改一下（v1 → v2 …），浏览器才会认为 sw.js 变了、重新拉一遍 shell。
 */

const VERSION = 'v10';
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

function putCache(req, res){
  if (res && res.status === 200 && res.type === 'basic') {
    const copy = res.clone();
    caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
  }
  return res;
}

/* 文档先看网络：新代码必须第一次打开就到手。
   网络慢或断网时退回缓存，离线体验不受影响。 */
function netFirst(req){
  const hit = caches.match(req, { ignoreSearch: true });
  const net = fetch(req).then(function (res) {
    return putCache(req, res);
  }).catch(function () { return null; });
  // 2.5s 还没回网络就先给缓存，别让人对着白屏等
  const timeout = new Promise(function (resolve) {
    setTimeout(function () { resolve('TIMEOUT'); }, 2500);
  });
  return Promise.race([net, timeout]).then(function (r) {
    if (r && r !== 'TIMEOUT') return r;
    return hit.then(function (h) {
      return h || net.then(function (n2) { return n2 || new Response('', { status: 504 }); });
    });
  });
}

function cacheFirst(req){
  return caches.match(req, { ignoreSearch: true }).then(function (hit) {
    if (hit) {
      fetch(req).then(function (res) { putCache(req, res); }).catch(function () {});
      return hit;
    }
    return fetch(req).then(function (res) { return putCache(req, res); });
  });
}

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (err) { return; }
  if (url.origin !== self.location.origin) return;

  const isDoc = req.mode === 'navigate' ||
                /\/$|\/index\.html$/.test(url.pathname);

  e.respondWith(isDoc ? netFirst(req) : cacheFirst(req));
});
