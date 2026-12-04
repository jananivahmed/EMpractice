// Progress lives in this browser's localStorage. The scheduler only learns a rating if you tap "Send to schedule".
(function () {
  var KEY = "emready.v1";
  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || { ratings: {}, days: [] }; } catch (e) { return { ratings: {}, days: [] }; } }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
  function today(d) { d = d || new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  function record(id, rating, extra) {
    var s = load(); s.ratings[id] = Object.assign({ rating: rating, date: today() }, extra || {});
    if (s.days.indexOf(today()) < 0) s.days.push(today()); save(s);
  }
  function streak(days) {
    var set = {}; days.forEach(function (d) { set[d] = 1; });
    var d = new Date(), n = 0; if (!set[today(d)]) d.setDate(d.getDate() - 1);
    while (set[today(d)]) { n++; d.setDate(d.getDate() - 1); } return n;
  }
  function badge(r) { return r ? "<span class='badge b-" + r + "'>" + r + "</span>" : "<span class='badge b-none'>new</span>"; }
  var $ = function (s, r) { return (r || document).querySelector(s); }, $$ = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };

  var tdata = $("#topics");
  if (tdata) {                                   // ---------- index page
    var topics = JSON.parse(tdata.textContent), st = load(), seen = 0, shaky = [], byDomain = {};
    topics.forEach(function (t) { var r = st.ratings[t.id]; if (r) seen++; if (r && r.rating !== "nailed") shaky.push(t); (byDomain[t.domain] = byDomain[t.domain] || []).push(t); });
    $("#streak").textContent = streak(st.days); $("#seen").textContent = seen; $("#total").textContent = topics.length;
    function li(t) { var r = st.ratings[t.id]; return "<li class='t'><a href='t/" + t.id + ".html'>" + t.title + (t.pending ? " <span class='tag'>(content pending)</span>" : "") + "</a><span>" + badge(r && r.rating) + (r ? " <span class='tag'>" + r.date + "</span>" : "") + "</span></li>"; }
    $("#shaky").innerHTML = shaky.map(li).join("") || "<li class='tag'>Nothing flagged yet.</li>";
    $("#list").innerHTML = Object.keys(byDomain).map(function (d) { return "<h2>" + d + "</h2><ul class='tl'>" + byDomain[d].map(li).join("") + "</ul>"; }).join("");
    $("#reset").onclick = function () { if (confirm("Delete all progress stored on this device?")) { localStorage.removeItem(KEY); location.reload(); } };
    return;
  }

  var meta = $("#meta"); if (!meta) return;      // ---------- topic page
  meta = JSON.parse(meta.textContent);
  var params = new URLSearchParams(location.search), mode = params.get("mode");
  if (mode !== "case" && mode !== "walkthrough") mode = meta.hasCase ? "case" : "walkthrough";
  function showMode(m) {
    mode = m; $("#case").classList.toggle("hidden", m !== "case"); $("#walk").classList.toggle("hidden", m !== "walkthrough");
    $$("#modes button").forEach(function (b) { b.classList.toggle("sel", b.dataset.mode === m); });
    $("#timer").classList.remove("hidden");
  }
  $$("#modes button").forEach(function (b) { b.onclick = function () { showMode(b.dataset.mode); }; });
  showMode(mode);

  var t0 = Date.now(), timer = $("#timer");       // soft 15 minute guide, no alarms
  setInterval(function () { var s = Math.floor((Date.now() - t0) / 1000); timer.textContent = ("0" + Math.floor(s / 60)).slice(-2) + ":" + ("0" + s % 60).slice(-2) + " / 15:00"; }, 1000);

  function issueLink(rating) {
    if (!meta.repo) return "";
    var title = encodeURIComponent("rate " + meta.id + " " + rating);
    return "<p><a href='https://github.com/" + meta.repo + "/issues/new?title=" + title + "&body=Submit%20this%20issue%20to%20update%20the%20schedule.'>Send &ldquo;" + rating + "&rdquo; to the schedule</a> (opens GitHub; tap Submit)</p>";
  }
  var marks = {};
  function finish() {
    var v = Object.keys(marks).map(function (k) { return marks[k]; }), n = meta.items;
    if (v.length < n) return;
    var c = { right: 0, partly: 0, missed: 0 }; v.forEach(function (x) { c[x]++; });
    var rating = c.missed * 3 >= n ? "missed" : (c.missed || c.partly) ? "shaky" : "nailed";
    record(meta.id, rating, { right: c.right, partly: c.partly, missed: c.missed, total: n });
    var box = $("#summary"); box.classList.remove("hidden");
    box.innerHTML = "<b>Done.</b> " + c.right + " got it, " + c.partly + " partly, " + c.missed + " missed. Rated " + badge(rating) + issueLink(rating) +
      "<p class='tag'>Revisit the reference notes below for anything you missed. Sources are at the bottom.</p><p><a href='../index.html'>Back to topics</a></p>";
    box.scrollIntoView({ behavior: "smooth" });
  }
  $$(".item").forEach(function (item) {
    var k = item.dataset.k;
    $(".reveal", item).onclick = function () { $(".ans", item).classList.remove("hidden"); this.classList.add("hidden"); };
    $$(".rate button", item).forEach(function (b) {
      b.onclick = function () {
        marks[k] = b.dataset.r; $$(".rate button", item).forEach(function (x) { x.classList.toggle("sel", x === b); }); finish();
      };
    });
  });
  $$("[data-w]").forEach(function (b) {
    b.onclick = function () { record(meta.id, b.dataset.w, { mode: "walkthrough" }); $("#wmsg").innerHTML = "Saved as " + badge(b.dataset.w) + issueLink(b.dataset.w); };
  });
})();
