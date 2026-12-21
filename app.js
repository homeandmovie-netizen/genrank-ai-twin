/* AI 취향 쌍둥이 — GenRank.com 공모전 2027 개발 트랙 출품작
 * 데이터: GenRank.com API v2 주간 스냅샷 (data/snapshot.json, 출처: GenRank.com)
 * 브라우저는 스냅샷만 읽습니다. API 키는 없습니다.
 */
(function () {
  'use strict';

  var ROUNDS = 5;
  var state = {
    snapshot: null,
    pool: [],
    rounds: [],
    index: 0,
    answers: [],
    locked: false,
    deepQ: null,
    deepC: null
  };

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function toast(msg) {
    var el = $('toast');
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.classList.remove('show'); }, 2600);
  }

  /* ---------- load data ---------- */
  function acceptSnapshot(snap) {
    if (!snap || !Array.isArray(snap.questions) || snap.questions.length < 3) {
      throw new Error('질문 데이터가 비어 있어요');
    }
    state.snapshot = snap;
    state.pool = snap.questions.filter(function (q) { return (q.diversity || 0) >= 3; });
    if (state.pool.length < ROUNDS) state.pool = snap.questions.slice();
    $('boot').hidden = true;
    applyMeta();
    applyDeepLink();
    renderExplore();
    resetToLanding();
    if (state.deepQ || state.deepC) showView('explore');
  }

  function loadData() {
    $('boot').hidden = false;
    $('errorBox').hidden = true;
    // 1) data/snapshot.js (window.GENRANK_SNAPSHOT) is loaded with the page, so the
    //    app works even where relative fetch is blocked. 2) fetch as a fallback.
    if (window.GENRANK_SNAPSHOT) {
      try { acceptSnapshot(window.GENRANK_SNAPSHOT); return; } catch (e) { /* try fetch */ }
    }
    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); }, 15000);
    fetch('data/snapshot.json', { cache: 'no-store', signal: ctrl.signal })
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (snap) {
        clearTimeout(timer);
        acceptSnapshot(snap);
      })
      .catch(function (err) {
        clearTimeout(timer);
        $('boot').hidden = true;
        $('errorBox').hidden = false;
        $('errorText').textContent = '이번 주 데이터를 받아오지 못했어요 (' + (err && err.message ? err.message : '네트워크 오류') + '). 잠시 뒤 다시 시도해 주세요.';
      });
  }

  /* ---------- GenRank.com links ---------- */
  function grQuestionUrl(q) { return 'https://www.genrank.com/ko-kr/q/' + encodeURIComponent(q.slug); }
  function grCategoryUrl(q) { return 'https://www.genrank.com/ko-kr/c/' + encodeURIComponent(q.category); }
  function grEntityUrl(name) { return 'https://www.genrank.com/ko-kr/e/' + encodeURIComponent(name); }

  /* ---------- 이번 주 데이터에서 발견 ---------- */
  function renderInsights() {
    var s = state.snapshot, qs = s.questions || [];
    var box = $('insightsBody');
    if (!box) return;
    var total = qs.length;
    var split3 = qs.filter(function (q) { return (q.diversity || 0) >= 3; }).length;
    var maxDiv = qs.reduce(function (m, q) { return Math.max(m, q.diversity || 0); }, 0);
    var mostSplit = qs.filter(function (q) { return (q.diversity || 0) === maxDiv; });
    var feat = mostSplit[0];
    var bestSame = null;
    qs.forEach(function (q) {
      var c = {};
      Object.keys(q.picks || {}).forEach(function (mid) {
        var p = q.picks[mid]; if (p && p.pick) c[p.pick] = (c[p.pick] || 0) + 1;
      });
      var top = Object.keys(c).sort(function (a, b) { return c[b] - c[a]; })[0];
      if (top && (!bestSame || c[top] > bestSame.n)) bestSame = { q: q, name: top, n: c[top] };
    });
    var cl = s.category_leaders || {};
    var keys = Object.keys(cl);
    var rows = [];
    rows.push('<p class="ins-big"><b>' + total + '</b>개 질문 중 <b>' + split3 + '</b>개에서 AI 6곳의 1순위가 <b>3가지 이상</b>으로 갈렸어요.</p>');
    if (feat) {
      rows.push('<a class="ins-card" href="?q=' + encodeURIComponent(feat.slug) + '"><span class="ins-tag">가장 크게 갈린 질문</span><b>' + esc(feat.text) + '</b><span class="ins-sub">AI 6곳이 서로 다른 ' + feat.diversity + '가지를 1순위로 골랐어요 · ' + esc(feat.category_label) + '</span></a>');
    }
    if (bestSame) {
      rows.push('<a class="ins-card" href="?q=' + encodeURIComponent(bestSame.q.slug) + '"><span class="ins-tag">가장 많이 겹친 답</span><b>' + esc(bestSame.q.text) + '</b><span class="ins-sub">AI 6곳 중 ' + bestSame.n + '곳이 “' + esc(bestSame.name) + '”을 1순위로 꼽았어요</span></a>');
    }
    if (keys.length) {
      var c0 = cl[keys[0]];
      var top3 = (c0.top3 || []).map(function (t) { return t.name; }).join(' · ');
      rows.push('<a class="ins-card" href="?c=' + encodeURIComponent(c0.key || keys[0]) + '"><span class="ins-tag">카테고리 주간 1~3위</span><b>' + esc(c0.label || c0.name || keys[0]) + ' — ' + esc(top3) + '</b><span class="ins-sub">GenRank.com 카테고리 ' + keys.length + '곳의 AI 6곳 합산 순위</span></a>');
    }
    box.innerHTML = rows.join('');
  }

  /* ---------- 지난 결과 (localStorage) ---------- */
  var LAST_KEY = 'ai-twin:last-result';
  function saveLastResult(r) {
    try {
      localStorage.setItem(LAST_KEY, JSON.stringify({
        name: r.top.name, match: r.top.match, total: r.total, week: weekText(), at: Date.now()
      }));
    } catch (e) { /* private mode */ }
  }
  function renderLastResult() {
    var el = $('lastResult');
    if (!el) return;
    var v = null;
    try { v = JSON.parse(localStorage.getItem(LAST_KEY) || 'null'); } catch (e) { v = null; }
    if (v && v.name) {
      el.hidden = false;
      el.innerHTML = '지난번 나의 AI 쌍둥이: <b>' + esc(v.name) + '</b> (' + v.match + '/' + v.total + ', ' + esc(v.week || '') + ' 측정) — 다시 하면 이번 주 결과를 새로 찾아요.';
    } else {
      el.hidden = true;
    }
  }

  /* ---------- deep links: ?q=<slug> · ?c=<category key> ---------- */
  function applyDeepLink() {
    var p = new URLSearchParams(location.search || '');
    var q = p.get('q'), c = p.get('c');
    state.deepQ = q || null;
    state.deepC = c || null;
    if (!q && !c) return;
    var s = state.snapshot;
    var targetQ = q ? s.questions.filter(function (x) { return x.slug === q; })[0] : null;
    if (targetQ) {
      document.title = targetQ.text + ' — AI별 1순위 | AI 취향 쌍둥이 (GenRank.com)';
    } else if (c) {
      var any = s.questions.filter(function (x) { return x.category === c; })[0];
      if (any) {
        document.title = any.category_label + ' GenRank.com 주간 순위·질문 | AI 취향 쌍둥이';
      } else {
        state.deepC = null;
      }
    } else {
      state.deepQ = null;
    }
  }

  function weekText() {
    var s = state.snapshot;
    return s && s.week_start ? s.week_start : '—';
  }

  function applyMeta() {
    var s = state.snapshot;
    $('landingWeek').textContent = 'GenRank.com 주간 측정 · 측정 주 ' + weekText();
    $('footerWeek').textContent = weekText();
    $('aboutWeek').textContent = weekText();
    $('aboutMethod').textContent = s.methodology_version || '—';
    $('exploreWeek').textContent = weekText();
    $('resultWeek').textContent = weekText();
    renderInsights();
    renderLastResult();
  }

  /* ---------- views ---------- */
  function showView(name) {
    var views = { quiz: 'viewQuiz', explore: 'viewExplore', about: 'viewAbout' };
    Object.keys(views).forEach(function (k) { $(views[k]).hidden = (k !== name); });
    document.querySelectorAll('.tab').forEach(function (t) {
      t.classList.toggle('is-active', t.getAttribute('data-view') === name);
    });
    window.scrollTo({ top: 0, behavior: 'instant' in window ? 'instant' : 'auto' });
  }

  function resetToLanding() {
    state.rounds = [];
    state.index = 0;
    state.answers = [];
    state.locked = false;
    $('round').hidden = true;
    $('result').hidden = true;
    $('landing').hidden = false;
    renderLastResult();
    showView('quiz');
  }

  /* ---------- quiz ---------- */
  function startQuiz() {
    state.rounds = shuffle(state.pool).slice(0, ROUNDS);
    state.index = 0;
    state.answers = [];
    state.locked = false;
    $('landing').hidden = true;
    $('result').hidden = true;
    $('round').hidden = false;
    showView('quiz');
    renderRound();
  }

  function renderRound() {
    var q = state.rounds[state.index];
    state.locked = false;
    $('roundCounter').textContent = (state.index + 1) + ' / ' + ROUNDS;
    $('progressBar').style.width = ((state.index) / ROUNDS * 100 + 8) + '%';
    $('roundCategory').textContent = q.category_label || q.category;
    $('roundQuestion').textContent = q.text;
    $('roundHint').hidden = false;
    $('roundHint').textContent = 'AI 6곳이 각자 1순위로 고른 것 중, 내 마음에 드는 하나를 고르세요.';
    $('reveal').hidden = true;

    var counts = {};
    Object.keys(q.picks).forEach(function (mid) {
      var p = q.picks[mid];
      if (!p || !p.pick) return;
      counts[p.pick] = (counts[p.pick] || 0) + 1;
    });
    var options = shuffle(Object.keys(counts));
    var box = $('roundOptions');
    box.innerHTML = '';
    options.forEach(function (name) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'option';
      b.setAttribute('data-pick', name);
      b.innerHTML = '<span>' + esc(name) + '</span><span class="arrow" aria-hidden="true">→</span>';
      b.addEventListener('click', function () { chooseOption(name); });
      box.appendChild(b);
    });
  }

  function chooseOption(choice) {
    if (state.locked) return;
    state.locked = true;
    var q = state.rounds[state.index];
    state.answers.push({ q: q, choice: choice });

    document.querySelectorAll('#roundOptions .option').forEach(function (b) {
      var isMine = b.getAttribute('data-pick') === choice;
      b.disabled = true;
      b.classList.toggle('picked', isMine);
      b.classList.toggle('muted', !isMine);
      if (isMine) b.querySelector('.arrow').textContent = '✓';
    });

    var models = state.snapshot.models || [];
    var matched = [];
    var pickRows = [];
    models.forEach(function (m) {
      var p = q.picks[m.id];
      if (!p || !p.pick) return;
      if (p.pick === choice) matched.push(m.name);
      pickRows.push({ model: m, pick: p.pick, mine: p.pick === choice });
    });

    $('revealChoice').innerHTML = matched.length
      ? '내 선택은 <b>' + esc(choice) + '</b> — 이걸 1순위로 꼽은 AI <b>' + matched.length + '/6</b>: ' + esc(matched.join(' · '))
      : '내 선택은 <b>' + esc(choice) + '</b>';

    var ul = $('revealPicks');
    ul.innerHTML = '';
    pickRows.sort(function (a, b) { return (b.mine ? 1 : 0) - (a.mine ? 1 : 0); }).forEach(function (r) {
      var li = document.createElement('li');
      if (r.mine) li.className = 'mine';
      li.innerHTML = '<span class="mname">' + esc(r.model.name) + '</span>' +
        '<span class="pname">' + esc(r.pick) + (r.mine ? '<span class="mine-badge">내 선택</span>' : '') + '</span>';
      ul.appendChild(li);
    });

    var leaderEl = $('revealLeader');
    if (q.leader) {
      var ok = q.leader === choice;
      leaderEl.innerHTML = '이 카테고리(<b>' + esc(q.category_label) + '</b>) GenRank.com 주간 1위는 <a href="' + grEntityUrl(q.leader) + '" target="_blank" rel="noopener"><b>' + esc(q.leader) + '</b></a> — ' +
        (ok ? '<span class="ok">내 선택과 일치!</span>' : '<span class="no">내 선택과는 달랐어요.</span>') +
        '<br><span style="color:var(--ink-3);font-size:13px">주간 1위는 질문 하나가 아니라 카테고리(AI 6곳 가중 합산) 순위예요.</span>';
    } else {
      leaderEl.textContent = '이 카테고리의 주간 1위 정보가 없어요.';
    }
    var rl = $('revealLinks');
    if (rl) {
      rl.innerHTML = '<a href="' + grQuestionUrl(q) + '" target="_blank" rel="noopener">이 질문 GenRank.com에서 보기 →</a>' +
        '<a href="' + grCategoryUrl(q) + '" target="_blank" rel="noopener">' + esc(q.category_label) + ' 카테고리 순위 보기 →</a>' +
        '<a href="?q=' + encodeURIComponent(q.slug) + '">이 질문 링크</a>';
    }

    var domains = [];
    models.forEach(function (m) {
      var p = q.picks[m.id];
      if (!p || !p.sources) return;
      p.sources.forEach(function (d) { if (domains.indexOf(d) === -1) domains.push(d); });
    });
    var srcEl = $('revealSources');
    if (domains.length) {
      $('revealSourcesBlock').hidden = false;
      srcEl.innerHTML = domains.slice(0, 6).map(function (d) { return '<code>' + esc(d) + '</code>'; }).join(' ');
    } else {
      srcEl.innerHTML = '이 질문의 응답에는 인용 출처가 없었어요.';
    }
    $('revealWeek').textContent = q.week_start || weekText();
    $('nextBtn').textContent = state.index + 1 >= ROUNDS ? '결과 보기 →' : '다음 라운드 →';
    $('progressBar').style.width = ((state.index + 1) / ROUNDS * 100) + '%';
    $('reveal').hidden = false;
    $('reveal').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function nextRound() {
    if (state.index + 1 >= ROUNDS) { showResult(); return; }
    state.index += 1;
    renderRound();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  /* ---------- result ---------- */
  function computeResult() {
    var models = state.snapshot.models || [];
    var rows = models.map(function (m) {
      var match = 0, played = 0;
      state.answers.forEach(function (a) {
        var p = a.q.picks[m.id];
        if (!p || !p.pick) return;
        played += 1;
        if (p.pick === a.choice) match += 1;
      });
      return { id: m.id, name: m.name, provider: m.provider, weight: m.weight || 0, match: match, played: played };
    });
    rows.sort(function (a, b) { return (b.match - a.match) || (b.weight - a.weight); });
    var top = rows[0] || { name: '—', match: 0, played: 0 };
    var consensus = 0, consensusPossible = 0;
    state.answers.forEach(function (a) {
      if (!a.q.leader) return;
      consensusPossible += 1;
      if (a.q.leader === a.choice) consensus += 1;
    });
    return { rows: rows, top: top, consensus: consensus, consensusPossible: consensusPossible, total: state.answers.length };
  }

  function showResult() {
    var r = computeResult();
    $('round').hidden = true;
    $('landing').hidden = true;
    $('result').hidden = false;
    showView('quiz');
    window.scrollTo({ top: 0, behavior: 'smooth' });

    $('twinName').textContent = r.top.name;
    var played = r.top.played || r.total;
    var sub;
    if (r.top.match === 0) {
      sub = '이번 5라운드에서는 아무 AI와도 1순위가 겹치지 않았어요. 당신만의 취향이네요! 한 번 더 도전해 보세요.';
    } else if (r.top.match >= 4) {
      sub = r.total + '라운드 중 ' + r.top.match + '번 같은 선택 — 거의 텔레파시 수준이에요.';
    } else {
      sub = r.total + '라운드 중 ' + r.top.match + '번 같은 1순위를 골랐어요.' + (r.top.match >= 2 ? ' 제법 닮았어요!' : '');
    }
    if (r.top.match === 0) {
      sub = r.total + '라운드 모두 AI 6곳의 1순위와 겹치지 않았어요. 당신만의 취향이네요!';
    }
    $('twinSub').textContent = sub;

    var bars = $('resultBars');
    bars.innerHTML = '';
    r.rows.forEach(function (row, i) {
      var div = document.createElement('div');
      div.className = 'bar-row' + (i === 0 ? ' top' : '');
      var pct = played ? Math.round(row.match / played * 100) : 0;
      div.innerHTML = '<span class="bar-name">' + esc(row.name) + '</span>' +
        '<span class="bar-track"><span class="bar-fill" style="width:' + Math.max(pct, 3) + '%"></span></span>' +
        '<span class="bar-val">' + row.match + '/' + played + '</span>';
      bars.appendChild(div);
    });

    $('consensusMain').textContent = r.consensusPossible
      ? r.consensus + ' / ' + r.consensusPossible + ' 라운드 일치'
      : '이번 카테고리에는 비교할 1위가 없어요';
    $('consensusSub').textContent = '내가 고른 것과 GenRank.com 카테고리 주간 1위가 같았던 횟수예요. AI 합의와 비슷할수록 ' +
      (r.consensus >= Math.ceil(r.consensusPossible / 2) ? '‘대중 취향’에 가깝고' : '‘개인의 취향’이 뚜렷해요.');

    state.result = r;
    saveLastResult(r);
    $('shareNote').textContent = '친구에게 결과를 보내고 서로의 AI 쌍둥이를 비교해 보세요.';
  }

  function shareText() {
    var r = state.result;
    if (!r) return '';
    var url = location.href.split('#')[0];
    var t = '나의 AI 취향 쌍둥이는 「' + r.top.name + '」 — ' + r.total + '라운드 중 ' + r.top.match + '번 같은 선택! ' +
      'GenRank.com 주간 데이터(' + weekText() + ')로 찾았어요. 너의 AI 쌍둥이는?\n' + url;
    return t;
  }

  function copyShare() {
    var text = shareText();
    if (navigator.share) {
      navigator.share({ title: 'AI 취향 쌍둥이', text: text, url: location.href.split('#')[0] }).catch(function () { });
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast('공유 문구를 복사했어요. 친구에게 붙여넣어 보세요.'); },
        function () { fallbackCopy(text); });
    } else {
      fallbackCopy(text);
    }
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.left = '-999px';
      document.body.appendChild(ta); ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      toast('공유 문구를 복사했어요.');
    } catch (e) { toast('복사가 안 돼요. 주소창의 링크를 복사해 보내 주세요.'); }
  }

  /* ---------- result card (canvas PNG) ---------- */
  function drawCard() {
    var r = state.result;
    var cv = $('resultCanvas');
    var ctx = cv.getContext('2d');
    var W = cv.width, H = cv.height;
    ctx.clearRect(0, 0, W, H);

    // background
    var g = ctx.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, '#fbf6ec'); g.addColorStop(1, '#f1e9d8');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // decorative twin circles
    ctx.globalAlpha = 0.16;
    ctx.fillStyle = '#ff5a36'; ctx.beginPath(); ctx.arc(W - 110, 130, 150, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#12b886'; ctx.beginPath(); ctx.arc(W - 230, 150, 130, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#7c5cff'; ctx.beginPath(); ctx.arc(90, H - 80, 160, 0, Math.PI * 2); ctx.fill();
    ctx.globalAlpha = 1;

    ctx.fillStyle = '#4a4a55';
    ctx.font = '700 34px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText('AI 취향 쌍둥이  ·  GenRank.com', 78, 120);

    ctx.fillStyle = '#1b1b1f';
    ctx.font = '800 76px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText('나의 AI 취향 쌍둥이는', 78, 260);

    // twin name (fit width)
    var name = r.top.name;
    var size = 120;
    ctx.font = '900 ' + size + 'px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    while (ctx.measureText(name).width > W - 160 && size > 56) { size -= 6; ctx.font = '900 ' + size + 'px "Apple SD Gothic Neo","Noto Sans KR",sans-serif'; }
    ctx.fillStyle = '#d63c1c';
    ctx.fillText(name, 78, 400);

    ctx.fillStyle = '#1b1b1f';
    ctx.font = '800 58px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText(r.total + '라운드 중 ' + r.top.match + '번 같은 선택', 78, 500);

    ctx.fillStyle = '#7b7b88';
    ctx.font = '600 32px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText('같은 질문에 AI 6곳이 각자 1순위로 고른 것 · 내 선택 비교', 78, 560);

    // bars
    var y = 640;
    r.rows.forEach(function (row, i) {
      ctx.fillStyle = i === 0 ? '#1b1b1f' : '#4a4a55';
      ctx.font = (i === 0 ? '800 ' : '700 ') + '34px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
      ctx.fillText(row.name, 78, y + 34);
      var barX = 470, barW = 420;
      ctx.fillStyle = '#e6dfd0';
      roundRect(ctx, barX, y + 8, barW, 34, 17); ctx.fill();
      var played = row.played || r.total;
      var pct = played ? row.match / played : 0;
      ctx.fillStyle = i === 0 ? '#ff5a36' : '#12b886';
      roundRect(ctx, barX, y + 8, Math.max(barW * pct, 24), 34, 17); ctx.fill();
      ctx.fillStyle = '#1b1b1f';
      ctx.font = '800 34px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
      ctx.fillText(row.match + '/' + played, barX + barW + 26, y + 34);
      y += 78;
    });

    // consensus
    ctx.fillStyle = '#1b1b1f';
    ctx.font = '800 40px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText('GenRank.com 주간 1위와 일치: ' + r.consensus + ' / ' + r.consensusPossible + ' 라운드', 78, y + 70);

    // footer
    ctx.fillStyle = '#7b7b88';
    ctx.font = '600 28px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText('측정 주 ' + weekText() + ' (한국 주간) · 데이터·순위: GenRank.com (출처: GenRank.com)', 78, H - 140);
    ctx.fillText('AI가 추천한 순위는 품질이나 판매 순위가 아닙니다.', 78, H - 96);
    ctx.fillStyle = '#d63c1c';
    ctx.font = '700 30px "Apple SD Gothic Neo","Noto Sans KR",sans-serif';
    ctx.fillText(location.host + location.pathname, 78, H - 44);

    return cv;
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function saveCard() {
    try {
      var cv = drawCard();
      var a = document.createElement('a');
      a.download = 'AI-취향-쌍둥이-' + (state.result ? state.result.top.name.replace(/[^\w가-힣]+/g, '-') : '결과') + '.png';
      a.href = cv.toDataURL('image/png');
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
      toast('결과 카드를 저장했어요. 카톡·인스타로 보내 보세요.');
    } catch (e) {
      toast('카드 저장이 안 돼요. 화면을 캡처해 보내 주세요.');
    }
  }

  /* ---------- explore ---------- */
  function renderExplore() {
    var s = state.snapshot;
    if (!s) return;
    $('exploreCount').textContent = s.questions.length;
    var box = $('exploreList');
    var qTerm = ($('exploreSearch').value || '').trim().toLowerCase();
    box.innerHTML = '';
    if (state.deepQ || state.deepC) {
      var info = document.createElement('div');
      info.className = 'card deep-banner';
      var label = '질문';
      if (state.deepC) {
        var any = s.questions.filter(function (x) { return x.category === state.deepC; })[0];
        if (any) label = any.category_label + ' 카테고리';
      }
      info.innerHTML = '<b>' + esc(label) + '</b> 결과만 보고 있어요. <a href="?">전체 ' + s.questions.length + '개 질문 보기 →</a>';
      box.appendChild(info);
    }
    var shown = 0;
    s.questions.forEach(function (q) {
      if (state.deepQ && q.slug !== state.deepQ) return;
      if (state.deepC && q.category !== state.deepC) return;
      var groups = {};
      Object.keys(q.picks).forEach(function (mid) {
        var p = q.picks[mid];
        if (!p || !p.pick) return;
        (groups[p.pick] = groups[p.pick] || []).push(mid);
      });
      var names = Object.keys(groups);
      var hay = (q.text + ' ' + q.category_label + ' ' + names.join(' ')).toLowerCase();
      if (qTerm && hay.indexOf(qTerm) === -1) return;
      shown += 1;
      var card = document.createElement('article');
      card.className = 'exp-card';
      card.id = 'q-' + q.slug;
      var picksHtml = names.map(function (n) {
        var multi = groups[n].length > 1;
        return '<span class="exp-pick' + (multi ? ' multi' : '') + '"><b>' + esc(n) + '</b> · ' + groups[n].length + '표</span>';
      }).join('');
      card.innerHTML = '<div class="exp-top"><a class="chip cat" href="?c=' + encodeURIComponent(q.category) + '">' + esc(q.category_label) + '</a>' +
        (q.leader ? '<a class="exp-leader" style="margin:0" href="' + grEntityUrl(q.leader) + '" target="_blank" rel="noopener">주간 1위 ' + esc(q.leader) + '</a>' : '') + '</div>' +
        '<h2 class="exp-q"><a href="?q=' + encodeURIComponent(q.slug) + '">' + esc(q.text) + '</a></h2>' +
        '<div class="exp-picks">' + picksHtml + '</div>' +
        '<p class="exp-leader">측정 주 ' + esc(q.week_start || weekText()) + ' · 출처: GenRank.com · ' +
        '<a href="' + grQuestionUrl(q) + '" target="_blank" rel="noopener">GenRank.com에서 보기 →</a></p>';
      box.appendChild(card);
    });
    if (!shown) {
      var empty = document.createElement('div');
      empty.className = 'card empty';
      empty.textContent = '검색 결과가 없어요. 다른 말로 검색해 보세요 (예: 치킨, 커피, 보드게임).';
      box.appendChild(empty);
    }
  }

  /* ---------- wire up ---------- */
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.tab').forEach(function (t) {
      t.addEventListener('click', function () {
        var v = t.getAttribute('data-view');
        if (!state.snapshot) return;
        if (v === 'explore' && (state.deepQ || state.deepC)) {
          state.deepQ = null; state.deepC = null;
          if (location.search) history.replaceState(null, '', location.pathname);
          document.title = 'AI 취향 쌍둥이 — 내 선택과 가장 닮은 AI는? | GenRank.com 데이터';
          renderExplore();
        }
        showView(v);
      });
    });
    $('brandBtn').addEventListener('click', function () {
      if (!state.snapshot) return;
      resetToLanding();
    });
    $('startBtn').addEventListener('click', function () { if (state.snapshot) startQuiz(); });
    $('nextBtn').addEventListener('click', nextRound);
    $('againBtn').addEventListener('click', startQuiz);
    $('shareCopyBtn').addEventListener('click', copyShare);
    $('saveCardBtn').addEventListener('click', saveCard);
    $('retryBtn').addEventListener('click', loadData);
    $('exploreSearch').addEventListener('input', function () {
      state.deepQ = null; state.deepC = null;
      renderExplore();
    });
    loadData();
  });
})();
