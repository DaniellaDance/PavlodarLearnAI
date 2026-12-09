"use strict";
var CACHE = "pavlodar-learn-ai-shell-v2";
var APP_SHELL = ["/", "/index.html", "/style.css", "/tutor-core.js", "/app.js", "/manifest.webmanifest", "/icons/app-icon.svg", "/offline.html"];
self.addEventListener("install", function (event) {
  event.waitUntil(caches.open(CACHE).then(function (cache) { return cache.addAll(APP_SHELL); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (event) {
  event.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (key) { return key.indexOf("pavlodar-learn-ai-shell-") === 0 && key !== CACHE; }).map(function (key) { return caches.delete(key); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (event) {
  if (event.request.method !== "GET") return;
  var url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith(caches.match(event.request).then(function (cached) {
    if (cached) return cached;
    return fetch(event.request).then(function (response) {
      if (response && response.ok) caches.open(CACHE).then(function (cache) { cache.put(event.request, response.clone()); });
      return response;
    }).catch(function () {
      if (event.request.mode === "navigate") return caches.match("/offline.html").then(function (page) { return page || caches.match("/index.html"); });
      return new Response("", {status:503, statusText:"Offline"});
    });
  }));
});