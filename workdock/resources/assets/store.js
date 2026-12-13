/* 船坞模块共享数据层（12 个模块统一走这里，避免各自实现 fetch/PUT）
   用法：
     SFStore.get(dataPath("todo")).then(render)
     SFStore.put(dataPath("todo"), data).then(...)
   约定：dataPath 由模块自己提供（拼 ../data/workbenches/<WB>/<name>.json）；
   非 2xx 抛错，调用方只需 catch 一次。 */
window.SFStore = {
  get: function (path) {
    return fetch(path, { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  },
  put: function (path, data) {
    return fetch(path, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json().catch(function () { return {}; });
    });
  }
};
