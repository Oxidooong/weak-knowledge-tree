# 在线体验：生成你的薄弱知识树

一行一道错题，把文字粘进下面的框里（可以带题干、错因、任意中文表述），点「开始分析」，就会立刻得到一棵按章节展开的彩色知识树。

**全部计算都在你自己的浏览器里完成，不联网、不上传任何数据**；答辩现场直接打开 `site/demo.html` 就能演示。

<div class="wkt-app" id="wkt-app">

<div class="wkt-toolbar">
  <button class="wkt-btn wkt-btn-primary" id="wkt-go" type="button">开始分析</button>
  <button class="wkt-btn" id="wkt-sample" type="button">载入 40 条示例错题</button>
  <button class="wkt-btn" id="wkt-clear" type="button">清空</button>
  <label>薄弱阈值
    <select id="wkt-threshold" class="wkt-btn">
      <option value="2">2 次</option>
      <option value="3" selected>3 次</option>
      <option value="4">4 次</option>
    </select>
  </label>
  <label><input type="checkbox" id="wkt-only-weak"> 只看薄弱分支</label>
</div>

<textarea id="wkt-input" class="wkt-textarea" spellcheck="false" placeholder="在这里粘贴错题，一行一道……"></textarea>

<div class="wkt-stats" id="wkt-stats"></div>
<div id="wkt-lines"></div>

<div class="wkt-legend">
  <span><i class="wkt-red"></i>红 = 薄弱（错误次数 ≥ 阈值）</span>
  <span><i class="wkt-orange"></i>橙 = 需巩固</span>
  <span><i class="wkt-green"></i>绿 = 已掌握</span>
</div>

<div id="wkt-tree"></div>
<div id="wkt-unmatched"></div>

</div>

<style>
.wkt-lines { margin: 0 0 14px; }
.wkt-lines-box {
  border: 1px solid var(--wkt-orange, #f59e0b);
  border-left: 4px solid var(--wkt-orange, #f59e0b);
  background: var(--wkt-orange-bg, #fff5e0);
  border-radius: 8px; padding: 10px 14px; font-size: .9rem;
}
.wkt-lines-box > b { display: block; margin-bottom: 8px; color: #b45309; }
.wkt-lines-ok { font-size: .88rem; opacity: .75; padding: 6px 2px; }
.wkt-lines-list { list-style: none; margin: 0; padding: 0; }
.wkt-lines-list li {
  padding: 7px 0; border-top: 1px dashed var(--wkt-line, rgba(127,127,127,.28));
  display: flex; flex-wrap: wrap; gap: 6px; align-items: baseline;
}
.wkt-lineno {
  font-family: ui-monospace, Consolas, monospace; font-weight: 700;
  background: var(--wkt-red, #e5484d); color: #fff; border-radius: 4px;
  padding: 1px 7px; font-size: .8rem; white-space: nowrap;
}
.wkt-linetext { flex: 1 1 260px; word-break: break-all; }
.wkt-linetext mark {
  background: var(--wkt-red-bg, #fdecec); color: var(--wkt-red, #e5484d);
  padding: 0 3px; border-radius: 3px;
}
.wkt-suggest { font-size: .82rem; opacity: .85; width: 100%; }
.wkt-mini {
  cursor: pointer; border: 1px solid var(--wkt-line, rgba(127,127,127,.4));
  background: transparent; color: inherit; border-radius: 5px;
  padding: 2px 8px; font-size: .78rem; white-space: nowrap;
}
.wkt-mini:hover { border-color: var(--wkt-orange, #f59e0b); }
.wkt-copied { color: var(--wkt-green, #2e9e5b); }
[data-md-color-scheme="slate"] .wkt-lines-box > b { color: var(--wkt-orange, #fbbf24); }
</style>

<script>
/* 未识别行明细：指出具体行号、高亮可疑说法、可定位/复制，方便补关键词 */
(function () {
  "use strict";
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function allKeywords(tree) {
    var out = [];
    (tree.chapters || []).forEach(function (ch) {
      (ch.points || []).forEach(function (p) {
        (p.keywords || []).forEach(function (kw) { out.push({ kw: kw, pid: p.id }); });
      });
    });
    return out;
  }
  /* 与 diagnose.py / demo.js 相同的最长关键词优先规则 */
  function matchPoint(text, kws) {
    var best = null;
    for (var i = 0; i < kws.length; i++) {
      var k = kws[i];
      if (text.indexOf(k.kw) !== -1 && (best === null || k.kw.length > best.kw.length)) best = k;
    }
    return best;
  }
  function offset(ls, i) {
    var n = 0;
    for (var j = 0; j < i; j++) n += ls[j].length + 1;
    return n;
  }
  /* 猜出最该补进关键词表的说法：先取「」/引号里的内容，再退化为去掉套话的短语 */
  function guess(text) {
    var m = text.match(/[「“"'『]([^」”"'』]{1,20})[」”"'』]/);
    if (m) return m[1];
    var t = text.replace(/^第\s*\d+\s*题做错了[:：]?\s*/, "")
                .replace(/，?错因是.*$/, "").trim();
    return t || text.trim();
  }
  function highlight(text, phrase) {
    var safe = esc(text);
    if (!phrase) return safe;
    return safe.split(esc(phrase)).join("<mark>" + esc(phrase) + "</mark>");
  }
  function render() {
    var box = document.getElementById("wkt-lines"), ta = document.getElementById("wkt-input");
    if (!box || !ta || !window.WKT_TREE) return;
    var lines = ta.value.split(/\r?\n/), kws = allKeywords(window.WKT_TREE), bad = [], total = 0;
    lines.forEach(function (text, i) {
      if (!text.trim()) return;
      total++;
      if (!matchPoint(text, kws)) {
        bad.push({ line: i + 1, start: offset(lines, i),
                   text: text, phrase: guess(text) });
      }
    });
    if (!bad.length) {
      box.innerHTML = '<div class="wkt-lines-ok">✓ 已检查 ' + total +
        ' 行，全部识别成功，没有需要补关键词的行。</div>';
      return;
    }
    var html = '<div class="wkt-lines-box"><b>⚠ 未识别 ' + bad.length + ' 行（共 ' + total +
      ' 行）——下面是具体行号，点「定位」可直接跳到原文那一行</b><ul class="wkt-lines-list">';
    bad.forEach(function (b) {
      html += '<li><span class="wkt-lineno">第 ' + b.line + ' 行</span>' +
        '<span class="wkt-linetext">' + highlight(b.text, b.phrase) + '</span>' +
        '<button class="wkt-mini" type="button" data-act="goto" data-start="' + b.start +
          '" data-len="' + b.text.length + '">定位</button>' +
        '<button class="wkt-mini" type="button" data-act="copy" data-phrase="' +
          esc(b.phrase) + '">复制说法</button>' +
        '<span class="wkt-suggest">建议增加知识点关键词表：<b>' + esc(b.phrase) +
          '</b> → 加到 <code>knowledge_tree.json</code> 对应知识点的 <code>keywords</code>，再运行 ' +
          '<code>python code/diagnose.py --emit-js</code></span></li>';
    });
    box.innerHTML = html + "</ul></div>";
  }
  function legacyCopy(text, done) {
    var tmp = document.createElement("textarea");
    tmp.value = text; tmp.style.position = "fixed"; tmp.style.opacity = "0";
    document.body.appendChild(tmp); tmp.select();
    try { document.execCommand("copy"); done(); } catch (err) { /* 浏览器禁用时忽略 */ }
    document.body.removeChild(tmp);
  }
  function onClick(e) {
    var btn = e.target.closest ? e.target.closest("button[data-act]") : null;
    if (!btn) return;
    if (btn.dataset.act === "goto") {
      var ta = document.getElementById("wkt-input");
      var s = parseInt(btn.dataset.start, 10), len = parseInt(btn.dataset.len, 10);
      ta.focus();
      ta.setSelectionRange(s, s + len);
      var before = ta.value.slice(0, s).split(/\r?\n/).length - 1;
      var lh = parseFloat(getComputedStyle(ta).lineHeight) || 20;
      ta.scrollTop = Math.max(0, (before - 2) * lh);
    } else if (btn.dataset.act === "copy") {
      var phrase = btn.dataset.phrase, b = btn;
      function done() {
        b.textContent = "已复制"; b.classList.add("wkt-copied");
        setTimeout(function () {
          b.textContent = "复制说法"; b.classList.remove("wkt-copied");
        }, 1500);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(phrase).then(done, function () { legacyCopy(phrase, done); });
      } else { legacyCopy(phrase, done); }
    }
  }
  function init() {
    var box = document.getElementById("wkt-lines");
    if (!box || box.dataset.ready) return;
    box.dataset.ready = "1";
    box.addEventListener("click", onClick);
    ["wkt-go", "wkt-sample", "wkt-clear", "wkt-threshold", "wkt-only-weak"].forEach(function (id) {
      var el = document.getElementById(id);
      if (!el) return;
      ["click", "change"].forEach(function (ev) {
        el.addEventListener(ev, function () { setTimeout(render, 0); });
      });
    });
    var ta = document.getElementById("wkt-input"), timer = null;
    if (ta) ta.addEventListener("input", function () {
      clearTimeout(timer); timer = setTimeout(render, 150);
    });
    render();
    setTimeout(render, 0);  // 等 demo.js 填入默认文本后再刷新一次
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else { init(); }
  if (typeof document$ !== "undefined" && document$.subscribe) document$.subscribe(init);
})();
</script>

## 说明

1. 先点「载入 40 条示例错题」，看看默认阈值 3 下的结果：红色 5 个、橙色 16 个、绿色 6 个；
2. 把阈值改成 2 或 4，观察红色节点数从 5 变成 12 或 2 —— 这就是[实验 B](experiment.md)；
3. 勾选「只看薄弱分支」，得到一棵精简树，适合贴在展板上；
4. 故意输入一句表里没有的说法（例如「关于『十字相乘法』的题目做错了」，"十字相乘法"不在关键词表里），会出现**未识别**提示——这正是发现新关键词、改进关键词表的过程。现在统计卡片下方会直接列出**未识别的是第几行**、高亮可疑说法，还能「定位」跳到原文那一行、「复制说法」拿去补进关键词表；边改边看，明细会实时更新；
5. 补进 `knowledge_tree.json` 后运行 `python code/diagnose.py --emit-js`，网页数据就会同步更新。

!!! note "前后端一致"
    网页使用的树和示例数据，是由 `code/diagnose.py --emit-js` 从同一份 `knowledge_tree.json` 与 `wrong_questions.csv` 生成的；网页里的匹配规则（最长关键词优先）与 Python 版完全相同，所以网页和命令行跑出的结果一致。这一点在答辩时很有说服力。
