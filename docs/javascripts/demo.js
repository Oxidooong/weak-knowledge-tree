/*
 * 在线体验：粘贴错题 -> 关键词匹配 -> 统计错误次数 -> 渲染薄弱知识树
 * 纯前端、零依赖、不联网、不上传任何数据（可直接用 file:// 打开 site/ 里的网页）
 * 数据与 code/diagnose.py 完全一致：由 diagnose.py --emit-js 生成 tree-data.js
 */
(function () {
  "use strict";

  var LABEL = { red: "薄弱", orange: "需巩固", green: "已掌握" };

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function allKeywords(tree) {
    var out = [];
    tree.chapters.forEach(function (ch) {
      ch.points.forEach(function (p) {
        p.keywords.forEach(function (kw) { out.push({ kw: kw, pid: p.id, pname: p.name, cid: ch.id }); });
      });
    });
    return out;
  }

  // 最长关键词优先；长度相同取知识树中靠前的节点（与 Python 版一致）
  function matchPoint(text, kws) {
    var best = null;
    for (var i = 0; i < kws.length; i++) {
      var k = kws[i];
      if (text.indexOf(k.kw) !== -1 && (best === null || k.kw.length > best.kw.length)) best = k;
    }
    return best;
  }

  function statusOf(n, t) {
    if (n === 0) return "green";
    return n >= t ? "red" : "orange";
  }

  function analyze(lines, tree, kws, threshold, onlyWeak) {
    var counts = {}, matched = [], unmatched = [], right = 0, goldTotal = 0;
    lines.forEach(function (text, i) {
      var hit = matchPoint(text, kws);
      if (!hit) { unmatched.push({ id: "第" + (i + 1) + "行", text: text }); return; }
      counts[hit.pid] = (counts[hit.pid] || 0) + 1;
      matched.push({ idx: i, text: text, hit: hit });
    });
    // 若使用自带的示例数据，可用 gold 字段算匹配正确率
    if (window.WKT_SAMPLES && lines.length === window.WKT_SAMPLES.length) {
      matched.forEach(function (m) {
        var s = window.WKT_SAMPLES[m.idx];
        if (s && s.gold) { goldTotal++; if (m.hit.pid === s.gold) right++; }
      });
    }
    return { counts: counts, matched: matched, unmatched: unmatched,
             right: right, goldTotal: goldTotal, threshold: threshold, onlyWeak: onlyWeak };
  }

  function renderStats(r, lines) {
    var n = { red: 0, orange: 0, green: 0 };
    (window.WKT_TREE.chapters || []).forEach(function (ch) {
      ch.points.forEach(function (p) { n[statusOf(r.counts[p.id] || 0, r.threshold)]++; });
    });
    var acc = r.goldTotal ? (r.right / r.goldTotal * 100).toFixed(0) + "%" : "—";
    var items = [
      ["输入错题", lines.length],
      ["自动识别", r.matched.length],
      ["未识别", r.unmatched.length],
      ["薄弱(红)", n.red],
      ["需巩固(橙)", n.orange],
      ["已掌握(绿)", n.green],
      ["匹配正确率", acc]
    ];
    document.getElementById("wkt-stats").innerHTML = items.map(function (x) {
      return '<div class="wkt-stat"><b>' + esc(x[1]) + "</b><span>" + esc(x[0]) + "</span></div>";
    }).join("");
  }

  function renderTree(r) {
    var st = r.counts, t = r.threshold;
    var html = '<ul class="wkt-tree">';
    window.WKT_TREE.chapters.forEach(function (ch) {
      var total = 0, pts = [];
      ch.points.forEach(function (p) {
        var n = st[p.id] || 0;
        total += n;
        var s = statusOf(n, t);
        if (r.onlyWeak && s === "green") return;
        pts.push('<li><span class="wkt-node wkt-' + s + '">' +
          '<span class="wkt-count">' + n + "</span>" +
          "<span>" + esc(p.name) + "</span>" +
          '<small class="wkt-tag">' + LABEL[s] + "</small>" +
          "</span></li>");
      });
      if (r.onlyWeak && total === 0) return;
      html += "<li><span class=\"wkt-chapter\">" + esc(ch.name) +
        ' <small class="wkt-tag">下属合计 ' + total + " 次</small></span>" +
        "<ul>" + pts.join("") + "</ul></li>";
    });
    html += "</ul>";
    document.getElementById("wkt-tree").innerHTML = html;
  }

  function renderUnmatched(r) {
    var box = document.getElementById("wkt-unmatched");
    if (!r.unmatched.length) { box.innerHTML = ""; return; }
    box.innerHTML = '<div class="wkt-note"><b>未识别 ' + r.unmatched.length +
      " 条</b>：把这些说法补进 <code>knowledge_tree.json</code> 对应知识点的 " +
      "<code>keywords</code> 里，再运行一次 <code>diagnose.py --emit-js</code>，正确率就会提高。</div>" +
      '<ul class="wkt-unmatched">' + r.unmatched.slice(0, 10).map(function (u) {
        return "<li>" + esc(u.id) + "：" + esc(u.text) + "</li>";
      }).join("") + "</ul>";
  }

  function run() {
    var app = document.getElementById("wkt-app");
    if (!app || !window.WKT_TREE) return;
    var tree = window.WKT_TREE, kws = allKeywords(tree);
    var raw = document.getElementById("wkt-input").value;
    var lines = raw.split(/\r?\n/).map(function (s) { return s.trim(); })
                   .filter(function (s) { return s.length > 0; });
    var t = parseInt(document.getElementById("wkt-threshold").value, 10) || 3;
    var onlyWeak = document.getElementById("wkt-only-weak").checked;
    var r = analyze(lines, tree, kws, t, onlyWeak);
    renderStats(r, lines);
    renderTree(r);
    renderUnmatched(r);
  }

  function init() {
    var app = document.getElementById("wkt-app");
    if (!app || app.dataset.ready) return;
    app.dataset.ready = "1";

    document.getElementById("wkt-go").addEventListener("click", run);
    document.getElementById("wkt-threshold").addEventListener("change", run);
    document.getElementById("wkt-only-weak").addEventListener("change", run);
    document.getElementById("wkt-sample").addEventListener("click", function () {
      document.getElementById("wkt-input").value =
        (window.WKT_SAMPLES || []).map(function (s) { return s.text; }).join("\n");
      run();
    });
    document.getElementById("wkt-clear").addEventListener("click", function () {
      document.getElementById("wkt-input").value = "";
      run();
    });
    document.getElementById("wkt-input").value =
      "第1题做错了：关于「绝对值」的题目，错因是符号看错。\n" +
      "第2题做错了：关于「去括号」的题目，错因是概念记混。\n" +
      "第3题做错了：关于「去分母」的题目，错因是步骤漏写。";
    run();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
  if (typeof document$ !== "undefined" && document$.subscribe) document$.subscribe(init);
})();
