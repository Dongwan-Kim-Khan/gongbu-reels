/* 공부 릴스 모션 키트 v2 — 모든 장면이 같이 쓰는 시간·카메라·자막·효과음 도구. (MIT, LICENSE 참고)
   장면 폴더(examples/<이름>/ 또는 my_reels/<이름>/)의 index.html에서
   <script src="../../engine/kit/kit.js"></script> 다음에 KIT.scene({...}) 하나만 부르면 된다.
   렌더러(engine/render.py)는 window.__ready / __duration / __setCues / __setWords / __seek / __sfx / __bgm 을 쓴다.

   KIT.scene({
     cues: [{text, start}],          // script.json과 같은 기본 큐
     duration: 40,                    // 기본 총길이(초). __setCues 뒤에는 마지막 문장 끝 + tail
     tail: 2.2,                       // 마지막 말 끝난 뒤 여유
     bgm: {name: "mysong", gain: 0.13},   // 선택. 장면 폴더나 engine/bgm/ 의 <name>.mp3 (렌더러가 깔아 준다). 없으면 null
     fonts: ["900 40px 'Noto Sans KR'"],  // 선택. 미리 불러 둘 글꼴(CSS font 문법)
     captions: {...} | false,        // 자막 스타일(아래 KIT.captions 참고). false면 장면이 직접 그림
     build(K) {...},                  // 타이밍이 바뀔 때마다 다시 불림: K.cue/K.word로 시각을 잡고 K.sfx로 효과음 등록
     draw(t, K) {...},                // t초 화면을 '동기적으로' 그린다(순수 함수)
   })
   K.cue(i)            i번째 문장 시작초      K.end(i)  i번째 문장 끝(다음 문장 시작 또는 끝)
   K.word(i, "단어")   i번째 문장에서 그 단어를 '실제로 말하기 시작한' 초 (못 찾으면 문장 안 글자 위치로 추정)
   K.wordEnd(i, "단어") 그 단어를 다 말한 초
   K.sfx(t, name, gain=1)  효과음 등록: whoosh swish pop tick boom riser ding blip thud glitch
   K.duration          현재 총길이
*/
(function () {
  const KIT = {};
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, p) => a + (b - a) * p;
  KIT.clamp = clamp; KIT.lerp = lerp;
  KIT.prog = (t, t0, d) => clamp((t - t0) / Math.max(1e-6, d));
  const E = KIT.ease = {
    linear: p => p,
    inQuad: p => p * p, outQuad: p => 1 - (1 - p) * (1 - p),
    inCubic: p => p * p * p, outCubic: p => 1 - Math.pow(1 - p, 3),
    inOutCubic: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2,
    outExpo: p => p >= 1 ? 1 : 1 - Math.pow(2, -10 * p),
    inExpo: p => p <= 0 ? 0 : Math.pow(2, 10 * p - 10),
    inOutExpo: p => p <= 0 ? 0 : p >= 1 ? 1 : p < .5 ? Math.pow(2, 20 * p - 10) / 2 : (2 - Math.pow(2, -20 * p + 10)) / 2,
    outBack: p => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); },
    outElastic: p => p <= 0 ? 0 : p >= 1 ? 1 : Math.pow(2, -10 * p) * Math.sin((p * 10 - .75) * (2 * Math.PI / 3)) + 1,
    // 감쇠 스프링(오버슈트 한 번): 도장·팝업에 좋음
    spring: (p, k = 9, z = .45) => p <= 0 ? 0 : 1 - Math.exp(-z * k * p) * Math.cos(k * Math.sqrt(1 - z * z) * p),
  };
  // 고정 시드 난수(Math.random 금지)
  KIT.rng = function (seed = 1) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
  // 결정적 흔들림(카메라 손떨림·글리치)
  KIT.noise = (t, f = 1, seed = 0) => Math.sin(t * f * 6.283 + seed * 12.9898) * .6 + Math.sin(t * f * 2.13 * 6.283 + seed * 78.233) * .4;

  // 키프레임 보간: kf = [{t, ...값, ease}] (t 오름차순). 값은 숫자만.
  KIT.keys = function (kf, t) {
    if (!kf.length) return {};
    if (t <= kf[0].t) return Object.assign({}, kf[0]);
    for (let i = 0; i < kf.length - 1; i++) {
      const a = kf[i], b = kf[i + 1];
      if (t < b.t) {
        const p = (E[b.ease || "inOutCubic"] || E.inOutCubic)(clamp((t - a.t) / Math.max(1e-6, b.t - a.t)));
        const o = {}; for (const k in b) if (typeof b[k] === "number" && k !== "t" && typeof a[k] === "number") o[k] = lerp(a[k], b[k], p);
        return o;
      }
    }
    return Object.assign({}, kf[kf.length - 1]);
  };

  // 가상 카메라: 큰 '월드'(예: 3000×5000 div)를 무대(1080×1920) 위에서 이동·확대·회전.
  // kf: [{t, x, y, zoom, rot, ease}]  x,y = 화면 중앙에 올 월드 좌표.  shake: 진폭(px)
  KIT.camera = function (worldEl, opts = {}) {
    const cam = { kf: [], shake: [] };
    cam.set = kf => { cam.kf = kf.slice().sort((a, b) => a.t - b.t); };
    cam.addShake = (t0, d, amp = 14) => cam.shake.push({ t0, d, amp });
    cam.state = t => {
      const s = Object.assign({ x: 540, y: 960, zoom: 1, rot: 0 }, KIT.keys(cam.kf, t));
      // 아주 약한 상시 드리프트(정지 화면 방지)
      const drift = opts.drift === undefined ? 4 : opts.drift;
      s.x += KIT.noise(t, .07, 1) * drift; s.y += KIT.noise(t, .05, 2) * drift;
      for (const k of cam.shake) { const p = (t - k.t0) / k.d; if (p >= 0 && p <= 1) { const a = k.amp * (1 - p); s.x += KIT.noise(t, 9, 3) * a; s.y += KIT.noise(t, 11, 4) * a; s.rot += KIT.noise(t, 7, 5) * a * .02; } }
      return s;
    };
    cam.apply = t => {
      const s = cam.state(t);
      worldEl.style.transformOrigin = "0 0";
      worldEl.style.transform = `translate(540px,960px) rotate(${s.rot}deg) scale(${s.zoom}) translate(${-s.x}px,${-s.y}px)`;
      return s;
    };
    return cam;
  };

  // 단어 자막(릴스식): 2~3어절씩 끊어 띄우고, 지금 말하는 어절만 강조색. 문장 전체를 깔지 않는다.
  // style: {y:1450, size:58, color:"#fff", hi:"#F2B134", font:"'Noto Sans KR'", weight:900, stroke:"rgba(0,0,0,.85)", box:false, maxChars:11}
  KIT.captions = function (stage, style = {}) {
    const st = Object.assign({ y: 1450, size: 58, color: "#FFFFFF", hi: "#F2B134", font: "'Noto Sans KR', 'Malgun Gothic', sans-serif", weight: 900, stroke: "rgba(0,0,0,.9)", box: false, maxChars: 11, maxWords: 3 }, style);
    const el = document.createElement("div");
    el.className = "kit-cap";
    el.style.cssText = `position:absolute;left:72px;right:72px;top:${st.y}px;transform:translateY(-50%);text-align:center;font-family:${st.font};font-weight:${st.weight};font-size:${st.size}px;line-height:1.25;color:${st.color};letter-spacing:-.01em;pointer-events:none;z-index:50;` +
      (st.box ? `background:${st.box};padding:14px 26px;border-radius:18px;left:50%;right:auto;transform:translate(-50%,-50%);white-space:nowrap;` : `-webkit-text-stroke:${Math.round(st.size / 9)}px ${st.stroke};paint-order:stroke fill;text-shadow:0 6px 18px rgba(0,0,0,.55);`);
    stage.appendChild(el);
    let groups = [];
    const cap = { el, style: st, groups: () => groups };
    cap.rebuild = words => {
      groups = [];
      let g = null;
      for (const w of words) {
        const len = g ? g.words.reduce((n, x) => n + x.w.length, 0) + w.w.length : 0;
        if (!g || g.cue !== w.cue || g.words.length >= st.maxWords || len > st.maxChars) { g = { cue: w.cue, words: [] }; groups.push(g); }
        g.words.push(w);
      }
      groups.forEach(g => { g.t0 = g.words[0].t0 - .05; });
      groups.forEach((g, i) => { g.t1 = i + 1 < groups.length ? groups[i + 1].t0 - .05 : g.words[g.words.length - 1].t1 + .6; if (i + 1 < groups.length && groups[i + 1].cue !== g.cue) g.t1 = Math.min(g.t1, g.words[g.words.length - 1].t1 + .35); });
    };
    let last = "";
    cap.draw = (t, hidden) => {
      const g = hidden ? null : groups.find(g => t >= g.t0 && t < g.t1);
      if (!g) { if (last) { el.innerHTML = ""; last = ""; } el.style.opacity = 0; return; }
      const html = g.words.map(w => { const on = t >= w.t0 - .03 && t < w.t1 + .08; return `<span style="color:${on ? st.hi : st.color}">${w.w.replace(/</g, "&lt;")}</span>`; }).join(" ");
      if (html !== last) { el.innerHTML = html; last = html; }
      const p = clamp((t - g.t0) / .12);
      el.style.opacity = 1;
      el.style.transform = (st.box ? "translate(-50%,-50%)" : "translateY(-50%)") + ` scale(${lerp(.9, 1, E.outBack(p))})`;
    };
    return cap;
  };

  KIT.scene = function (S) {
    const K = { cues: S.cues.map(c => Object.assign({}, c)), words: null, sfxList: [], duration: S.duration || 40 };
    const tail = S.tail === undefined ? 2.2 : S.tail;
    const norm = s => (s || "").replace(/[^가-힣0-9A-Za-z぀-ヿ一-鿿]/g, "");
    K.cue = i => K.cues[Math.max(0, Math.min(K.cues.length - 1, i))].start;
    K.end = i => i + 1 < K.cues.length ? K.cues[i + 1].start : (K.speechEnd || K.duration - tail);
    // 단어 시각 추정(브라우저 미리보기용): 문장 안 글자 위치 비례
    function estimateWords() {
      const out = [];
      K.cues.forEach((c, i) => {
        const toks = c.text.split(/\s+/).filter(x => norm(x));
        const n = toks.reduce((a, x) => a + norm(x).length, 0) || 1;
        const t0 = K.cue(i) + .1, t1 = K.end(i) - .35; let acc = 0;
        toks.forEach(x => { const a = t0 + (t1 - t0) * acc / n; acc += norm(x).length; out.push({ cue: i, w: x, t0: a, t1: t0 + (t1 - t0) * acc / n }); });
      });
      return out;
    }
    function find(i, word, endTime) {
      const ws = (K.words || []).filter(w => w.cue === i);
      const q = norm(word);
      if (q && ws.length) {
        // 어절을 이어 붙인 글자열에서 q 위치를 찾고, 그 글자가 속한 어절의 시각을 돌려준다
        let s = "", owner = [];
        ws.forEach((w, k) => { const n = norm(w.w); s += n; for (let j = 0; j < n.length; j++) owner.push(k); });
        const at = s.indexOf(q);
        if (at >= 0) {
          const w0 = ws[owner[at]], w1 = ws[owner[Math.min(owner.length - 1, at + q.length - 1)]];
          return endTime ? w1.t1 : w0.t0;
        }
      }
      // 못 찾으면: 문장 텍스트 안 위치로 비례 추정
      const txt = norm(K.cues[i].text), at = q ? txt.indexOf(q) : -1;
      const p = at < 0 ? 0 : (at + (endTime ? q.length : 0)) / Math.max(1, txt.length);
      return lerp(K.cue(i) + .1, K.end(i) - .3, p);
    }
    K.word = (i, w) => find(i, w, false);
    K.wordEnd = (i, w) => find(i, w, true);
    K.sfx = (t, name, gain = 1) => { K.sfxList.push({ t: Math.max(0, +t.toFixed(3)), name, gain }); };

    let cap = null; window.__KIT_DEBUG = () => ({ cap, K });
    function rebuild() {
      if (!K.words) K.words = estimateWords();
      K.speechEnd = Math.max(...K.words.map(w => w.t1), K.cues[K.cues.length - 1].start + 1);
      K.duration = Math.max(S.minDuration || 0, K.speechEnd + tail);
      K.sfxList = [];
      if (S.build) S.build(K);
      if (cap) cap.rebuild(K.words);
      window.__duration = K.duration;
    }
    window.__cues = K.cues.map(c => ({ text: c.text, start: c.start }));
    window.__setCues = starts => { starts.forEach((s, i) => { if (K.cues[i]) K.cues[i].start = s; }); K.words = window.__wordsData ? window.__wordsData : null; rebuild(); };
    window.__setWords = ws => { window.__wordsData = ws; K.words = ws; rebuild(); };
    window.__seek = t => { if (S.draw) S.draw(t, K); if (cap) cap.draw(t, S.hideCaptions ? S.hideCaptions(t, K) : false); };
    Object.defineProperty(window, "__sfx", { get: () => K.sfxList.slice().sort((a, b) => a.t - b.t), configurable: true });
    window.__bgm = S.bgm || null;

    async function ready() {
      const stage = document.getElementById("stage");
      if (S.captions !== false) cap = KIT.captions(stage, S.captions || {});
      // 글꼴: 화면에 쓰는 글자를 미리 불러 둔다(한글 웹폰트는 글자별 분할 로딩)
      try {
        const sample = (document.body.innerText || "") + S.cues.map(c => c.text).join(" ") + (S.extraText || "");
        const fams = S.fonts || ["900 40px 'Noto Sans KR'", "700 40px 'Noto Serif KR'", "500 40px 'IBM Plex Mono'"];
        await Promise.all(fams.map(f => document.fonts.load(f, sample).catch(() => 0)));
        await document.fonts.ready;
      } catch (e) {}
      await Promise.all([...document.images].map(im => im.decode ? im.decode().catch(() => 0) : 0));
      if (S.init) await S.init(K);
      rebuild();
      window.__ready = true;
      const q = new URLSearchParams(location.search);
      if (q.has("t")) { window.__seek(parseFloat(q.get("t"))); return; }
      if (q.has("render")) { window.__seek(0); return; }
      const t0 = performance.now();
      const loop = () => { window.__seek(((performance.now() - t0) / 1000) % K.duration); requestAnimationFrame(loop); };
      requestAnimationFrame(loop);
    }
    if (document.readyState === "complete") ready(); else addEventListener("load", ready);
    return K;
  };
  window.KIT = KIT;
})();
