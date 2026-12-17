/* Match analysis: a short written report on one match, the first section of every Match Centre.
   Assembled from rules over the match file (shots, goals, line-ups, saves) and the season bundle
   (team stats, earlier results): nothing is estimated or invented beyond what those numbers say.
   window.MATCH_STORY(host, D, rec, season) fills `host`; D is the unpacked match file, rec its
   row in the season bundle (may be null), season the bundle itself (for form streaks).
   English with Hebrew in data-he (the site's language switch swaps it). */
(function () {
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function bi(en, he, tag, cls) { tag = tag || "p"; return "<" + tag + (cls ? ' class="' + cls + '"' : "") + ' data-he="' + esc(he) + '">' + esc(en) + "</" + tag + ">"; }
  function sum(a, f) { return a.reduce(function (t, x) { return t + (f(x) || 0); }, 0); }
  // toFixed, like the scoreboard and the momentum chart: a sum such as 1.7249999 then reads 1.72 everywhere on the
  // page (Math.round(x * 100) made it 1.73 here only, because 1.7249999 * 100 = 172.5)
  function f2(x) { return Number(x).toFixed(2); }
  function f1(x) { return (Math.round(x * 10) / 10).toFixed(1); }
  function pct(x) { return Math.round(x * 100); }
  function nth(n) { var s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  function times(n) { return n === 2 ? "twice" : n === 3 ? "three times" : n + " times"; }
  function timesHe(n) { return n === 2 ? "פעמיים" : n === 3 ? "שלוש פעמים" : n + " פעמים"; }

  // Goals distribution of one side: each shot is a coin with its xG as the chance of a goal.
  function goalDist(shots) {
    var p = [1];
    shots.forEach(function (s) {
      var q = Math.min(Math.max(+s.xg || 0, 0), 0.99), n = new Array(p.length + 1).fill(0);
      for (var i = 0; i < p.length; i++) { n[i] += p[i] * (1 - q); n[i + 1] += p[i] * q; }
      p = n;
    });
    return p;
  }
  function outcome(hs, as) {
    var h = goalDist(hs), a = goalDist(as), w = 0, d = 0, l = 0;
    for (var i = 0; i < h.length; i++) for (var j = 0; j < a.length; j++) {
      var p = h[i] * a[j];
      if (i > j) w += p; else if (i === j) d += p; else l += p;
    }
    return { home: w, draw: d, away: l };
  }

  function players(D, side) {
    var L = (D.lineups || {})[side] || {};
    return [].concat(Array.isArray(L.starters) ? L.starters : [], Array.isArray(L.subs) ? L.subs : []);
  }

  // Form before and after this match, from the season bundle's earlier results.
  function streakLine(D, rec, season) {
    var all = ((season && season.matches) || []).filter(function (m) { return m.played && m.hs != null && m.as != null; });
    if (!rec || !all.length) return null;
    var when = String(rec.kickoff || rec.date || D.date || "");
    function res(team, m) { var mine = m.home === team ? m.hs : m.as, theirs = m.home === team ? m.as : m.hs; return mine > theirs ? "W" : mine < theirs ? "L" : "D"; }
    function before(team) {
      return all.filter(function (m) { return (m.home === team || m.away === team) && String(m.kickoff || m.date || "") < when && String(m.id) !== String(rec.id); })
        .sort(function (a, b) { return String(a.kickoff || a.date).localeCompare(String(b.kickoff || b.date)); })
        .map(function (m) { return res(team, m); });
    }
    function run(arr, ok) { var n = 0; for (var i = arr.length - 1; i >= 0 && ok(arr[i]); i--) n++; return n; }
    var out = [];
    [["home", rec.home], ["away", rec.away]].forEach(function (t) {
      var team = t[1], prev = before(team), now = res(team, rec);
      if (now === "W") {
        var winless = run(prev, function (r) { return r !== "W"; }), wins = run(prev, function (r) { return r === "W"; });
        if (winless >= 3 && winless < prev.length + 1) out.push([team + "'s first win in " + (winless + 1) + " games.", "הניצחון הראשון של " + team + " אחרי " + winless + " משחקים בלי ניצחון."]);
        else if (wins >= 2) out.push([team + "'s " + nth(wins + 1) + " win in a row.", "הניצחון ה־" + (wins + 1) + " ברציפות של " + team + "."]);
      } else if (now === "L") {
        var unbeaten = run(prev, function (r) { return r !== "L"; }), losses = run(prev, function (r) { return r === "L"; });
        if (unbeaten >= 5) out.push(["It ends " + team + "'s " + unbeaten + "-game unbeaten run.", "זה עוצר רצף של " + unbeaten + " משחקים בלי הפסד של " + team + "."]);
        else if (losses >= 2) out.push([team + " have now lost " + (losses + 1) + " in a row.", team + " הפסידה " + (losses + 1) + " משחקים ברציפות."]);
      } else {
        var unb = run(prev, function (r) { return r !== "L"; });
        if (unb >= 5) out.push([team + " are unbeaten in " + (unb + 1) + " games.", team + " לא הפסידה כבר " + (unb + 1) + " משחקים."]);
      }
    });
    return out.length ? [out.map(function (x) { return x[0]; }).join(" "), out.map(function (x) { return x[1]; }).join(" ")] : null;
  }

  // Wording variants: each slot has several phrasings ([en, he] pairs); the match id picks one, so
  // a match always reads the same while different matches read differently.
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function picker(seed) { return function (slot, list) { return list[hash(seed + "|" + slot) % list.length]; }; }

  // What kind of match it was, from the score line and the order of the goals.
  function matchKind(goals, hsc, asc) {
    var margin = Math.abs(hsc - asc), total = hsc + asc, w = hsc > asc ? "home" : hsc < asc ? "away" : null;
    var s = { home: 0, away: 0 }, worst = { home: 0, away: 0 }, prevRes = "D", decider = null;
    goals.forEach(function (g) {
      s[g.team]++;
      worst.home = Math.min(worst.home, s.home - s.away); worst.away = Math.min(worst.away, s.away - s.home);
      var r = s.home > s.away ? "H" : s.home < s.away ? "A" : "D";
      if (r !== prevRes) decider = g;
      prevRes = r;
    });
    var k = { winner: w, margin: margin, total: total, worst: worst, decider: decider };
    if (!total) k.type = "goalless";
    else if (w && margin >= 3) k.type = "rout";
    else if (w && worst[w] <= -1) k.type = "comeback";
    else if (w && decider && decider.team === w && decider.min >= 85) k.type = "late";
    else if (total >= 5) k.type = w ? "thriller" : "highdraw";
    else if (!w && hsc >= 2) k.type = "highdraw";
    else if (w && total === 1) k.type = "narrow";
    else k.type = w ? "win" : "draw";
    return k;
  }

  // The opening sentence: says the score, in words that fit the kind of match.
  function leadLine(V, k, name, score, pw) {
    var W = k.winner, L = W ? (W === "home" ? "away" : "home") : null;
    if (!W) {
      var H = name.home, A = name.away, sc = score.home + "-" + score.away;
      if (k.type === "goalless") return V("lead", [
        [H + " and " + A + " drew 0-0.", H + " ו־" + A + " סיימו 0-0."],
        ["No goals between " + H + " and " + A + ".", "בלי שערים בין " + H + " ל־" + A + "."],
        [H + " v " + A + " ended goalless.", "המשחק בין " + H + " ל־" + A + " נגמר בלי שערים."]]);
      if (k.type === "highdraw") return V("lead", [
        [H + " and " + A + " shared " + (score.home + score.away) + " goals in a " + sc + " draw.", H + " ו־" + A + " חלקו " + (score.home + score.away) + " שערים בתיקו " + sc + "."],
        ["Goals at both ends, no winner: " + H + " " + sc + " " + A + ".", "שערים בשני הצדדים ובלי מנצחת: " + H + " " + sc + " " + A + "."],
        ["An open game between " + H + " and " + A + " finished " + sc + ".", "משחק פתוח בין " + H + " ל־" + A + " נגמר " + sc + "."]]);
      return V("lead", [
        [H + " and " + A + " drew " + sc + ".", H + " ו־" + A + " סיימו " + sc + "."],
        [H + " " + sc + " " + A + ": the points were shared.", H + " " + sc + " " + A + ": הנקודות התחלקו."],
        ["Honours even: " + H + " " + sc + " " + A + ".", "אין מנצחת: " + H + " " + sc + " " + A + "."]]);
    }
    var w = name[W], l = name[L], s = Math.max(score.home, score.away) + "-" + Math.min(score.home, score.away);
    var dn = -k.worst[W], dmin = k.decider ? k.decider.min : null;
    switch (k.type) {
      case "rout": if (pw != null && pw < 0.6) return V("lead", [
        [w + " put " + Math.max(score.home, score.away) + " past " + l + ", " + s + ".", w + " הבקיעה " + Math.max(score.home, score.away) + " שערים ל־" + l + ", " + s + "."],
        ["A big scoreline for " + w + ": " + s + " against " + l + ".", "תוצאה גדולה ל־" + w + ": " + s + " מול " + l + "."]]);
        return V("lead", [
        [w + " ran over " + l + ", " + s + ".", w + " דרסה את " + l + ", " + s + "."],
        ["A one-sided game: " + w + " beat " + l + " " + s + ".", "משחק חד־צדדי: " + w + " ניצחה את " + l + " " + s + "."],
        [l + " had no answer as " + w + " won " + s + ".", "ל־" + l + " לא היו תשובות, ו־" + w + " ניצחה " + s + "."]]);
      case "comeback": return V("lead", [
        [w + " came from " + (dn === 1 ? "a goal" : dn + " goals") + " down to beat " + l + " " + s + ".", w + " חזרה מפיגור של " + (dn === 1 ? "שער" : dn + " שערים") + " וניצחה את " + l + " " + s + "."],
        ["A turnaround: " + w + " were behind and still beat " + l + " " + s + ".", "מהפך: " + w + " פיגרה ובכל זאת ניצחה את " + l + " " + s + "."],
        [l + " led, but " + w + " won " + s + ".", l + " הובילה, אבל " + w + " ניצחה " + s + "."]]);
      case "late": return V("lead", [
        [w + " beat " + l + " " + s + " with a winner in the " + nth(dmin) + " minute.", w + " ניצחה את " + l + " " + s + " עם שער ניצחון בדקה ה־" + dmin + "."],
        ["Decided at the death: " + w + " " + s + " " + l + ", the winner in the " + nth(dmin) + " minute.", "הוכרע ברגע האחרון: " + w + " ניצחה את " + l + " " + s + ", שער הניצחון בדקה ה־" + dmin + "."],
        [w + " left it late, beating " + l + " " + s + " (winner: " + nth(dmin) + " minute).", w + " השאירה את זה לסוף וניצחה את " + l + " " + s + " (שער הניצחון בדקה ה־" + dmin + ")."]]);
      case "thriller": return V("lead", [
        [w + " beat " + l + " " + s + " in a " + k.total + "-goal game.", w + " ניצחה את " + l + " " + s + " במשחק של " + k.total + " שערים."],
        ["Goals everywhere: " + w + " " + s + " " + l + ".", "שערים בכל מקום: " + w + " ניצחה את " + l + " " + s + "."],
        ["An open, end-to-end game went " + w + "'s way, " + s + " against " + l + ".", "משחק פתוח מצד לצד הלך לטובת " + w + ", " + s + " מול " + l + "."]]);
      case "narrow": return V("lead", [
        [w + " edged " + l + " 1-0.", w + " גברה על " + l + " 1-0."],
        ["One goal was enough: " + w + " beat " + l + " 1-0.", "שער אחד הספיק: " + w + " ניצחה את " + l + " 1-0."],
        [w + " beat " + l + " by the narrowest of margins, 1-0.", w + " ניצחה את " + l + " בהפרש המינימלי, 1-0."]]);
      default: return V("lead", [
        [w + " beat " + l + " " + s + ".", w + " ניצחה את " + l + " " + s + "."],
        [w + " took the points against " + l + ", " + s + ".", w + " לקחה את הנקודות מול " + l + ", " + s + "."],
        [s + " to " + w + " against " + l + ".", s + " ל־" + w + " מול " + l + "."]]);
    }
  }

  function story(D, rec, season) {
    var H = D.home.name, A = D.away.name, hsc = D.home.score, asc = D.away.score;
    if (hsc == null || asc == null) return null;
    var V = picker(String((rec && rec.id) || (H + "|" + A + "|" + (D.date || ""))));
    var shots = D.shots || [], goals = (D.goals || []).slice().sort(function (a, b) { return (a.min || 0) - (b.min || 0); });
    var sh = { home: shots.filter(function (s) { return s.team === "home"; }), away: shots.filter(function (s) { return s.team === "away"; }) };
    var xg = { home: sum(sh.home, function (s) { return s.xg; }), away: sum(sh.away, function (s) { return s.xg; }) };
    var name = { home: H, away: A }, score = { home: hsc, away: asc }, other = { home: "away", away: "home" };
    var st = (rec && rec.stats) || {};
    var lines = [];

    // 1 · the result, and whether the chances back it up
    var kind = matchKind(goals, hsc, asc);
    if (shots.length) {
      var p = outcome(sh.home, sh.away), ch, lead = leadLine(V, kind, name, score, kind.winner ? p[kind.winner] : null);
      if (hsc !== asc) {
        var w = hsc > asc ? "home" : "away", l = other[w], pw = p[w], W = name[w], Ln = name[l];
        var xs = f2(xg[w]) + " xG to " + f2(xg[l]), hxs = f2(xg[w]) + " xG מול " + f2(xg[l]), P = pct(pw), PL = pct(p[l]);
        if (pw >= 0.6) ch = V("chance", [
          ["The chances back it up: " + xs + ". Replaying every shot with its xG, " + W + " win this game " + P + "% of the time.",
           "המצבים מגבים את זה: " + hxs + ". אם משחקים מחדש כל בעיטה לפי ה־xG שלה, " + W + " מנצחת במשחק כזה ב־" + P + "% מהפעמים."],
          ["No fluke: " + xs + ", a win for " + W + " " + P + "% of the time when every shot is replayed with its xG.",
           "זה לא היה מזל: " + hxs + ", ניצחון של " + W + " ב־" + P + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה."],
          ["Deserved on the chances, " + xs + ": replay every shot with its xG and " + W + " take this game " + P + "% of the time.",
           "מגיע לפי המצבים, " + hxs + ": אם משחקים מחדש כל בעיטה לפי ה־xG שלה, " + W + " לוקחת את המשחק ב־" + P + "% מהפעמים."]]);
        else if (pw < 0.35) ch = V("chance", [
          ["It came against the run of the chances: " + xs + ". Replaying every shot with its xG, " + W + " win only " + P + "% of the time, and " + Ln + " " + PL + "%.",
           "זה הגיע למרות המצבים: " + hxs + ". אם משחקים מחדש כל בעיטה לפי ה־xG שלה, " + W + " מנצחת רק ב־" + P + "% מהפעמים, ו־" + Ln + " ב־" + PL + "%."],
          [Ln + " will wonder how they lost: " + xs + ". Replay every shot with its xG and " + Ln + " win " + PL + "% of the time, " + W + " only " + P + "%.",
           Ln + " תתהה איך הפסידה: " + hxs + ". אם משחקים מחדש כל בעיטה לפי ה־xG שלה, " + Ln + " מנצחת ב־" + PL + "% מהפעמים, ו־" + W + " רק ב־" + P + "%."],
          ["The numbers say " + W + " were fortunate: " + xs + ", a win only " + P + "% of the time when every shot is replayed with its xG (" + Ln + " " + PL + "%).",
           "המספרים אומרים ש־" + W + " התמזלה: " + hxs + ", ניצחון רק ב־" + P + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה (" + Ln + " ב־" + PL + "%)."]]);
        else ch = V("chance", [
          ["On chances it was close: " + xs + ". Replaying every shot with its xG, " + W + " win it " + P + "% of the time.",
           "מבחינת מצבים זה היה צמוד: " + hxs + ". אם משחקים מחדש כל בעיטה לפי ה־xG שלה, " + W + " מנצחת ב־" + P + "% מהפעמים."],
          ["Little separated them on chances, " + xs + ": " + W + " win this game " + P + "% of the time when every shot is replayed with its xG.",
           "מעט הפריד ביניהן במצבים, " + hxs + ": " + W + " מנצחת במשחק כזה ב־" + P + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה."],
          ["It could have gone either way: " + xs + ", a " + W + " win " + P + "% of the time when every shot is replayed with its xG.",
           "זה יכול היה ללכת לשני הכיוונים: " + hxs + ", ניצחון של " + W + " ב־" + P + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה."]]);
      } else {
        var fav = p.home >= p.away ? "home" : "away", F = name[fav], fx = f2(xg[fav]) + " xG to " + f2(xg[other[fav]]), hfx = f2(xg[fav]) + " xG מול " + f2(xg[other[fav]]);
        if (p[fav] >= 0.55) ch = V("chance", [
          [F + " will feel it was a win thrown away: " + fx + ", a win " + pct(p[fav]) + "% of the time when every shot is replayed with its xG.",
           F + " תרגיש שהחמיצה ניצחון: " + hfx + ", ניצחון ב־" + pct(p[fav]) + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה."],
          ["A win got away from " + F + ": " + fx + ". Replay every shot with its xG and they win " + pct(p[fav]) + "% of the time.",
           "ניצחון חמק מ־" + F + ": " + hfx + ". אם משחקים מחדש כל בעיטה לפי ה־xG שלה, היא מנצחת ב־" + pct(p[fav]) + "% מהפעמים."],
          [F + " made the better chances, " + fx + ", and win this game " + pct(p[fav]) + "% of the time when every shot is replayed with its xG.",
           F + " ייצרה את המצבים הטובים יותר, " + hfx + ", ומנצחת במשחק כזה ב־" + pct(p[fav]) + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה."]]);
        else ch = V("chance", [
          ["A fair result on chances: " + f2(xg.home) + " xG to " + f2(xg.away) + " (a draw " + pct(p.draw) + "% of the time when every shot is replayed with its xG).",
           "תוצאה הוגנת לפי המצבים: " + f2(xg.home) + " xG מול " + f2(xg.away) + " (תיקו ב־" + pct(p.draw) + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה)."],
          ["The chances were level too: " + f2(xg.home) + " xG to " + f2(xg.away) + ", a draw " + pct(p.draw) + "% of the time when every shot is replayed with its xG.",
           "גם המצבים היו שקולים: " + f2(xg.home) + " xG מול " + f2(xg.away) + ", תיקו ב־" + pct(p.draw) + "% מהפעמים כשמשחקים מחדש כל בעיטה לפי ה־xG שלה."],
          ["Neither side did enough to win it: " + f2(xg.home) + " xG to " + f2(xg.away) + " (" + H + " " + pct(p.home) + "%, draw " + pct(p.draw) + "%, " + A + " " + pct(p.away) + "% when every shot is replayed with its xG).",
           "אף קבוצה לא עשתה מספיק כדי לנצח: " + f2(xg.home) + " xG מול " + f2(xg.away) + " (" + H + " " + pct(p.home) + "%, תיקו " + pct(p.draw) + "%, " + A + " " + pct(p.away) + "% כשמשחקים מחדש כל בעיטה לפי ה־xG שלה)."]]);
      }
      lines.push(bi(lead[0] + " " + ch[0], lead[1] + " " + ch[1]));
      if (D.home.pens != null && D.away.pens != null) {
        var pwn = D.home.pens > D.away.pens ? H : A;
        lines.push(bi(pwn + " went through on penalties, " + Math.max(D.home.pens, D.away.pens) + "-" + Math.min(D.home.pens, D.away.pens) + ".",
          pwn + " עלתה בפנדלים, " + Math.max(D.home.pens, D.away.pens) + "-" + Math.min(D.home.pens, D.away.pens) + "."));
      }
    } else {
      lines.push(bi(H + " " + hsc + "-" + asc + " " + A + ". There are no shot events for this match, so the analysis stops here.",
        H + " " + hsc + "-" + asc + " " + A + ". אין למשחק הזה נתוני בעיטות, אז הניתוח נעצר כאן."));
      return lines;
    }

    // 2 · finishing: who made more (or less) of their chances, and the biggest miss
    var fin = [], hfin = [];
    ["home", "away"].forEach(function (t) {
      var g = goals.filter(function (x) { return x.team === t && !x.own; }).length, d = g - xg[t];
      var nsh = sh[t].length, sot = sh[t].filter(function (s) { return s.onTarget; }).length;
      var ge = g + (g === 1 ? " goal" : " goals"), gh = g === 1 ? "שער אחד" : g + " שערים", det = " (" + nsh + " shots, " + sot + " on target).", hdet = " (" + nsh + " בעיטות, " + sot + " למסגרת).", v;
      if (d >= 1) v = V("fin-" + t, [
        [name[t] + " were clinical: " + ge + " from " + f2(xg[t]) + " xG" + det, name[t] + " הייתה יעילה מאוד: " + gh + " מ־" + f2(xg[t]) + " xG" + hdet],
        [name[t] + " made the most of what they had: " + ge + " from just " + f2(xg[t]) + " xG" + det, name[t] + " הוציאה את המקסימום ממה שהיה לה: " + gh + " מ־" + f2(xg[t]) + " xG בלבד" + hdet],
        ["Sharp finishing from " + name[t] + ": " + ge + ", well above their " + f2(xg[t]) + " xG" + det, "גימור חד של " + name[t] + ": " + gh + ", הרבה מעל ה־" + f2(xg[t]) + " xG שלה" + hdet]]);
      else if (d <= -1) v = V("fin-" + t, [
        [name[t] + " wasted their chances: " + ge + " from " + f2(xg[t]) + " xG" + det, name[t] + " בזבזה את המצבים: " + gh + " מ־" + f2(xg[t]) + " xG" + hdet],
        [name[t] + " should have scored more: " + f2(xg[t]) + " xG brought only " + ge + det, name[t] + " הייתה צריכה לכבוש יותר: " + f2(xg[t]) + " xG הביאו רק " + gh + hdet],
        ["Poor finishing cost " + name[t] + ": " + ge + " from " + f2(xg[t]) + " xG" + det, "הגימור החלש עלה ל־" + name[t] + ": " + gh + " מ־" + f2(xg[t]) + " xG" + hdet]]);
      if (v) { fin.push(v[0]); hfin.push(v[1]); }
    });
    var miss = shots.filter(function (s) { return !s.goal; }).sort(function (a, b) { return b.xg - a.xg; })[0];
    if (miss && miss.xg >= 0.3) {
      var pen = miss.sit === "Penalty";
      var mp = miss.player + " (" + name[miss.team] + ")", mx = f2(miss.xg), wood = miss.post ? [" that hit the woodwork.", " שנעצר בקורה."] : [".", "."];
      var mv = pen ? V("miss", [
        [mp + " missed a penalty in the " + nth(miss.min) + " minute.", mp + " החמיץ פנדל בדקה ה־" + miss.min + "."],
        ["A penalty went begging in the " + nth(miss.min) + " minute: " + mp + " failed to score.", "פנדל הלך לפח בדקה ה־" + miss.min + ": " + mp + " לא כבש."]]) : V("miss", [
        ["The biggest miss: " + mp + " in the " + nth(miss.min) + " minute, a " + mx + " xG chance" + wood[0], "ההחמצה הגדולה: " + mp + " בדקה ה־" + miss.min + ", מצב של " + mx + " xG" + wood[1]],
        ["The best chance that went begging fell to " + mp + " in the " + nth(miss.min) + " minute (" + mx + " xG)" + wood[0], "המצב הטוב ביותר שלא נוצל היה של " + mp + " בדקה ה־" + miss.min + " (" + mx + " xG)" + wood[1]],
        [mp + " will want the " + nth(miss.min) + "-minute chance back: " + mx + " xG, no goal" + wood[0], mp + " ירצה לקבל בחזרה את המצב מהדקה ה־" + miss.min + ": " + mx + " xG, בלי שער" + wood[1]]]);
      fin.push(mv[0]); hfin.push(mv[1]);
    }
    if (fin.length) lines.push(bi(fin.join(" "), hfin.join(" ")));

    // 3 · how it unfolded: first goal, comebacks, late deciders, the halves, red cards
    var flow = [], hflow = [];
    if (goals.length) {
      var s = { home: 0, away: 0 }, worst = { home: 0, away: 0 }, prevRes = "D", decider = null;
      goals.forEach(function (g) {
        s[g.team]++;
        worst.home = Math.min(worst.home, s.home - s.away); worst.away = Math.min(worst.away, s.away - s.home);
        var r = s.home > s.away ? "H" : s.home < s.away ? "A" : "D";
        if (r !== prevRes) decider = g;
        prevRes = r;
      });
      var g0 = goals[0], scorer0 = g0.own ? "an own goal" : g0.scorer, hscorer0 = g0.own ? "שער עצמי" : g0.scorer;
      var fr = hsc > asc ? "home" : hsc < asc ? "away" : null;
      if (!fr && worst.home <= -1 && worst.away <= -1) {
        flow.push("A back-and-forth game: both sides came from behind.");
        hflow.push("משחק הלוך־חזור: שתי הקבוצות חזרו מפיגור.");
      } else ["home", "away"].forEach(function (t) {
        if (worst[t] <= -1 && (!fr || (fr === t && kind.type !== "comeback"))) {
          var down = -worst[t];
          flow.push(name[t] + " came back from " + down + (down === 1 ? " goal" : " goals") + " down to " + (fr === t ? "win" : "draw") + ".");
          hflow.push(name[t] + " חזרה מפיגור של " + (down === 1 ? "שער" : down + " שערים") + (fr === t ? " וניצחה." : " לתיקו."));
        }
      });
      if (!flow.length) {
        var fv = V("first", [
          [name[g0.team] + " scored first, through " + scorer0 + " in the " + nth(g0.min) + " minute.", name[g0.team] + " פתחה את הניקוד, " + hscorer0 + " בדקה ה־" + g0.min + "."],
          ["The opener came in the " + nth(g0.min) + " minute: " + scorer0 + " for " + name[g0.team] + ".", "השער הראשון הגיע בדקה ה־" + g0.min + ": " + hscorer0 + " ל־" + name[g0.team] + "."],
          [(g0.min <= 15 ? "An early goal: " : "") + scorer0 + " put " + name[g0.team] + " ahead in the " + nth(g0.min) + " minute.", (g0.min <= 15 ? "שער מוקדם: " : "") + hscorer0 + " העלה את " + name[g0.team] + " ליתרון בדקה ה־" + g0.min + "."]]);
        flow.push(fv[0]); hflow.push(fv[1]);
      }
      if (decider && decider.min >= 80 && kind.type !== "late") {
        var who = decider.own ? "an own goal" : decider.scorer, hwho = decider.own ? "שער עצמי" : decider.scorer;
        flow.push("Settled late: " + who + " in the " + nth(decider.min) + " minute.");
        hflow.push("ההכרעה הגיעה מאוחר: " + hwho + " בדקה ה־" + decider.min + ".");
      }
      var byScorer = {};
      goals.forEach(function (g) { if (!g.own && g.scorer) byScorer[g.scorer] = (byScorer[g.scorer] || 0) + 1; });
      Object.keys(byScorer).forEach(function (n) {
        if (byScorer[n] >= 2) { flow.push(n + " scored " + times(byScorer[n]) + "."); hflow.push(n + " כבש " + timesHe(byScorer[n]) + "."); }
      });
    }
    var half = function (t, h) { return sum(sh[t].filter(function (s) { return h === 1 ? s.min <= 45 : s.min > 45; }), function (s) { return s.xg; }); };
    var h1 = half("home", 1) - half("away", 1), h2 = half("home", 2) - half("away", 2);
    if (Math.abs(h1) >= 0.5 && Math.abs(h2) >= 0.5 && (h1 > 0) !== (h2 > 0)) {
      var t1 = h1 > 0 ? "home" : "away", t2 = other[t1];
      flow.push(name[t1] + " had the better of the first half (" + f2(half(t1, 1)) + " xG to " + f2(half(t2, 1)) + "), " + name[t2] + " the second (" + f2(half(t2, 2)) + " to " + f2(half(t1, 2)) + ").");
      hflow.push(name[t1] + " הייתה טובה יותר במחצית הראשונה (" + f2(half(t1, 1)) + " xG מול " + f2(half(t2, 1)) + "), ו־" + name[t2] + " בשנייה (" + f2(half(t2, 2)) + " מול " + f2(half(t1, 2)) + ").");
    } else if (Math.abs(h1) >= 0.4 && Math.abs(h2) >= 0.4 && (h1 > 0) === (h2 > 0)) {
      var td = h1 > 0 ? "home" : "away";
      flow.push(name[td] + " created more in both halves (" + f2(half(td, 1)) + " and " + f2(half(td, 2)) + " xG, against " + f2(half(other[td], 1)) + " and " + f2(half(other[td], 2)) + ").");
      hflow.push(name[td] + " ייצרה יותר בשתי המחציות (" + f2(half(td, 1)) + " ו־" + f2(half(td, 2)) + " xG, מול " + f2(half(other[td], 1)) + " ו־" + f2(half(other[td], 2)) + ").");
    }
    ["home", "away"].forEach(function (t) {
      players(D, t).filter(function (q) { return q.rc; }).forEach(function (q) {
        flow.push(q.name + " (" + name[t] + ") was sent off" + (q.off != null ? " in the " + nth(q.off) + " minute." : "."));
        hflow.push(q.name + " (" + name[t] + ") הורחק" + (q.off != null ? " בדקה ה־" + q.off + "." : "."));
      });
    });
    if (flow.length) lines.push(bi(flow.join(" "), hflow.join(" ")));

    // 4 · control: the ball, the final third and the press
    var ctl = [], hctl = [];
    if (st.possession && st.possession[0] != null) {
      var pt = st.possession[0] >= st.possession[1] ? "home" : "away", pi = pt === "home" ? 0 : 1, po = 1 - pi;
      if (Math.abs(st.possession[0] - st.possession[1]) >= 10) {
        var lost = score[pt] < score[other[pt]], drew = score[pt] === score[other[pt]];
        var ex = D.extras || {}, tb = ex.touches_box, ft = ex.final_third;
        var extraEn = tb ? ", with " + tb[pi] + " touches in the opposition box to " + tb[po] : ft ? ", with " + ft[pi] + " final-third passes to " + ft[po] : "";
        var extraHe = tb ? ", עם " + tb[pi] + " נגיעות ברחבת היריבה מול " + tb[po] : ft ? ", עם " + ft[pi] + " מסירות בשליש האחרון מול " + ft[po] : "";
        ctl.push(name[pt] + " had " + st.possession[pi] + "% of the ball" + (st.passes ? " and " + st.passes[pi] + " passes to " + st.passes[po] : "") + extraEn +
          (lost ? ", and still lost." : drew ? ", but could not turn it into a win." : "."));
        hctl.push("ל־" + name[pt] + " היה הכדור " + st.possession[pi] + "% מהזמן" + (st.passes ? " ו־" + st.passes[pi] + " מסירות מול " + st.passes[po] : "") + extraHe +
          (lost ? ", ובכל זאת הפסידה." : drew ? ", אבל זה לא הספיק לניצחון." : "."));
      }
    }
    if (rec && rec.ppda_home != null && rec.ppda_away != null) {
      var ph = rec.ppda_home, pa = rec.ppda_away, pr = ph <= pa ? "home" : "away", lo = Math.min(ph, pa), hi = Math.max(ph, pa);
      if (lo <= 10 && hi - lo >= 5) {
        var pv = V("ppda", [
          [name[pr] + " pressed much higher: they let the opponent make " + f1(lo) + " passes per defensive action (PPDA), against " + f1(hi) + ".", name[pr] + " לחצה הרבה יותר גבוה: היא נתנה ליריבה " + f1(lo) + " מסירות לכל פעולה הגנתית (PPDA), מול " + f1(hi) + "."],
          [name[pr] + " pressed from the front: a PPDA of " + f1(lo) + " (passes allowed per defensive action), against " + f1(hi) + " for " + name[other[pr]] + ".", name[pr] + " לחצה מלפנים: PPDA של " + f1(lo) + " (מסירות שהיא אפשרה לכל פעולה הגנתית), מול " + f1(hi) + " של " + name[other[pr]] + "."]]);
        ctl.push(pv[0]); hctl.push(pv[1]);
      }
    }
    if (ctl.length) lines.push(bi(ctl.join(" "), hctl.join(" ")));

    // 5 · players: player of the match, the keepers
    var pl = [], hpl = [];
    var all = [].concat(players(D, "home").map(function (q) { return [q, "home"]; }), players(D, "away").map(function (q) { return [q, "away"]; }));
    var motm = all.filter(function (o) { return o[0].motm; })[0] ||
      all.filter(function (o) { return o[0].rating != null && (o[0].mins || 0) >= 30; }).sort(function (a, b) { return b[0].rating - a[0].rating; })[0];
    if (motm) {
      var q = motm[0], bits = [], hbits = [];
      if (q.rating != null) { bits.push("rating " + (+q.rating).toFixed(1)); hbits.push("ציון " + (+q.rating).toFixed(1)); }
      if (q.g) { bits.push(q.g + (q.g === 1 ? " goal" : " goals")); hbits.push(q.g === 1 ? "שער" : q.g + " שערים"); }
      if (q.a) { bits.push(q.a + (q.a === 1 ? " assist" : " assists")); hbits.push(q.a === 1 ? "בישול" : q.a + " בישולים"); }
      if (q.xg >= 0.3 && !q.g) { bits.push(f2(q.xg) + " xG"); hbits.push(f2(q.xg) + " xG"); }
      if (q.xa >= 0.3) { bits.push(f2(q.xa) + " xA"); hbits.push(f2(q.xa) + " xA"); }
      var who2 = q.name + " (" + name[motm[1]] + ")", be = bits.length ? ", " + bits.join(", ") : "", bh = hbits.length ? ", " + hbits.join(", ") : "";
      var mm = V("motm", [
        ["Player of the match: " + who2 + be + ".", "שחקן המשחק: " + who2 + bh + "."],
        ["The standout was " + who2 + be + ".", "הבולט על המגרש: " + who2 + bh + "."],
        ["Best on the pitch: " + who2 + be + ".", "הטוב ביותר על המגרש: " + who2 + bh + "."]]);
      pl.push(mm[0]); hpl.push(mm[1]);
    }
    ["home", "away"].forEach(function (t) {
      // shots this side's keeper faced: the other side's on-target efforts, with post-shot xG
      var faced = sh[other[t]].filter(function (s) { return s.onTarget; }), xgot = faced.map(function (s) { return s.xgot_fotmob != null ? s.xgot_fotmob : s.xgot_model; });
      if (!faced.length || xgot.some(function (v) { return v == null; })) return;
      var conceded = faced.filter(function (s) { return s.goal; }).length, prevd = sum(xgot, function (v) { return v; }) - conceded;
      var L = players(D, t), gk = L.filter(function (q) { return /^GK/.test(q.pos || ""); })[0] || L[0];
      if (!gk || Math.abs(prevd) < 0.8) return;
      var saves = faced.length - conceded;
      var sv = saves + (saves === 1 ? " save" : " saves"), hsv = saves === 1 ? "הצלה אחת" : saves + " הצלות", kv;
      if (prevd > 0) kv = V("gk-" + t, [
        [gk.name + " kept " + name[t] + " in it: " + sv + ", about " + f1(prevd) + " goals prevented by post-shot xG.", gk.name + " החזיק את " + name[t] + " במשחק: " + hsv + ", בערך " + f1(prevd) + " שערים שנמנעו לפי xG אחרי הבעיטה."],
        ["A big game from " + gk.name + " in the " + name[t] + " goal: " + sv + ", around " + f1(prevd) + " goals saved above expectation (post-shot xG).", "משחק גדול של " + gk.name + " בשער של " + name[t] + ": " + hsv + ", בערך " + f1(prevd) + " שערים מעל המצופה (xG אחרי הבעיטה)."]]);
      else kv = V("gk-" + t, [
        ["A rough day for " + gk.name + " (" + name[t] + "): " + conceded + " conceded from shots worth " + f1(prevd + conceded) + " post-shot xG.", "יום קשה ל־" + gk.name + " (" + name[t] + "): ספג " + conceded + " מבעיטות ששוות " + f1(prevd + conceded) + " xG אחרי הבעיטה."],
        [gk.name + " (" + name[t] + ") will want some of these back: " + conceded + " goals from shots worth " + f1(prevd + conceded) + " post-shot xG.", gk.name + " (" + name[t] + ") ירצה להחזיר חלק מהם: " + conceded + " שערים מבעיטות ששוות " + f1(prevd + conceded) + " xG אחרי הבעיטה."]]);
      pl.push(kv[0]); hpl.push(kv[1]);
    });
    if (pl.length) lines.push(bi(pl.join(" "), hpl.join(" ")));

    // 6 · form: streaks this result starts, extends or ends
    var sl = streakLine(D, rec, season);
    if (sl) lines.push(bi(sl[0], sl[1]));
    return lines;
  }

  window.MATCH_STORY = function (host, D, rec, season) {
    if (!host) return;
    var lines = null;
    try { lines = story(D, rec, season); } catch (e) { lines = null; }
    if (!lines || !lines.length) { host.closest(".mv-block") && (host.closest(".mv-block").style.display = "none"); return; }
    host.className = "mv-story";
    host.innerHTML = lines.join("") +
      bi("Written automatically from this match's data: every number comes from the shots, goals, line-ups and team stats on this page. " +
         "Win chances replay each shot as a coin flip with its xG as the chance of a goal (penalties included, own goals left out).",
         "נכתב אוטומטית מנתוני המשחק: כל מספר מגיע מהבעיטות, השערים, ההרכבים ונתוני הקבוצות בעמוד. " +
         "סיכויי הניצחון משחקים מחדש כל בעיטה כהטלת מטבע שבה ה־xG הוא הסיכוי לשער (כולל פנדלים, בלי שערים עצמיים).", "p", "mv-story-note");
  };
})();
