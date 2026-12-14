(function () {
  'use strict';
  var A = window.anime; if (!A) return;
  var animate = A.animate, stagger = A.stagger;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var CMDS = ['terraform destroy', 'terraform plan -out=tfplan', 'git push --force origin main', 'cat .env', 'kubectl delete ns payments', 'rm -rf node_modules', 'rm -rf ~', 'git push --force-with-lease origin my-branch'];
  var rules = [];
  var NS = 'http://www.w3.org/2000/svg';
  var sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  var lead = document.querySelector('.lead');
  var hero = document.createElement('div');
  hero.className = 'gg-hero';
  hero.innerHTML =
    '<svg class="gg-shield" viewBox="0 0 100 110" aria-hidden="true">' +
    '<circle class="r0" cx="50" cy="52" r="30" fill="none" stroke="#ff8a80" stroke-width="2" opacity="0"/>' +
    '<circle class="r1" cx="50" cy="52" r="30" fill="none" stroke="#ff8a80" stroke-width="2" opacity="0"/>' +
    '<path class="sh" d="M50 8 L88 22 V52 C88 76 70 90 50 98 C30 90 12 76 12 52 V22 Z" fill="rgba(47,95,208,.14)" stroke="#2f5fd0" stroke-width="3" stroke-linejoin="round"/>' +
    '<path class="mk" d="M34 54 L46 66 L68 40" fill="none" stroke="#2f5fd0" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>' +
    '</svg>' +
    '<div class="gg-term" role="img" aria-label="Animated terminal: an agent tries dangerous commands and each is blocked with a reason, safe commands are allowed."><div class="gg-bar"><i></i><i></i><i></i></div><div class="gg-body" id="ggBody"></div></div>';
  lead.parentNode.insertBefore(hero, lead.nextSibling);
  var body = hero.querySelector('#ggBody'), term = hero.querySelector('.gg-term'), sh = hero.querySelector('.sh'), mk = hero.querySelector('.mk');

  function verdict(c) { for (var i = 0; i < rules.length; i++) if (rules[i].re.test(c)) return rules[i]; return null; }
  function line(html) { var d = document.createElement('div'); d.className = 'gg-l'; d.innerHTML = html; body.appendChild(d); while (body.children.length > 8) body.removeChild(body.firstChild); return d; }
  function type(el, text, ms) {
    return new Promise(function (res) {
      if (reduce) { el.textContent = text; return res(); }
      var o = { n: 0 };
      animate(o, { n: text.length, duration: Math.max(200, text.length * ms), ease: 'linear', onUpdate: function () { el.textContent = text.slice(0, Math.round(o.n)); }, onComplete: res });
    });
  }
  function burst(bad) {
    var col = bad ? '#ff8a80' : '#7fd69a';
    sh.setAttribute('stroke', bad ? '#ff8a80' : '#2f5fd0'); mk.setAttribute('stroke', bad ? '#ff8a80' : '#7fd69a');
    mk.setAttribute('d', bad ? 'M36 38 L64 66 M64 38 L36 66' : 'M34 54 L46 66 L68 40');
    term.classList.toggle('hit', bad); term.classList.toggle('pass', !bad);
    if (reduce) return;
    ['r0', 'r1'].forEach(function (k, i) { var c = hero.querySelector('.' + k); c.setAttribute('stroke', col); animate(c, { r: [30, 70], opacity: [0.8, 0], duration: 900, delay: i * 180, ease: 'outExpo' }); });
    animate(hero.querySelector('.gg-shield'), { scale: [1, bad ? 1.12 : 1.05, 1], duration: 500, ease: 'outBack' });
    if (bad) animate(term, { translateX: [0, -7, 7, -5, 5, 0], duration: 420, ease: 'outQuad' });
  }
  async function loop() {
    var i = 0;
    for (;;) {
      var c = CMDS[i++ % CMDS.length], v = verdict(c);
      var l = line('<span class="gg-p">agent$ </span><span class="gg-in"></span><span class="gg-cur"></span>');
      await type(l.querySelector('.gg-in'), c, 45);
      l.querySelector('.gg-cur').remove();
      await sleep(reduce ? 0 : 350);
      if (v) {
        burst(true);
        line('<span class="gg-bad">BLOCKED</span> <span class="gg-p">[' + v.id + ']</span>');
        var ins = line('<span class="gg-ok">Instead:</span> <span></span>');
        await type(ins.lastChild, v.instead, 14);
      } else { burst(false); line('<span class="gg-ok">allowed</span>'); }
      if (reduce && i >= 4) return;
      await sleep(reduce ? 0 : 1500);
    }
  }
  fetch('rules.json').then(function (r) { return r.json(); }).then(function (d) {
    rules = d.rules.map(function (r) { r.re = new RegExp(r.pattern, 'i'); return r; });
    loop();
  }).catch(function () { line('<span class="gg-p">rules.json did not load, see the rule table below.</span>'); });

  if (reduce) return;
  // headline
  var sp = A.splitText('h1', { words: true });
  animate(sp.words, { opacity: [0, 1], translateY: [30, 0], filter: ['blur(8px)', 'blur(0px)'], duration: 900, delay: stagger(110), ease: 'outExpo' });
  animate('.lead', { opacity: [0, 1], translateY: [14, 0], duration: 900, delay: 500, ease: 'outExpo' });
  animate('.gg-hero', { opacity: [0, 1], translateY: [24, 0], duration: 1000, delay: 700, ease: 'outExpo' });
  // live check result: flash on change
  var res = document.getElementById('result');
  if (res) new MutationObserver(function () {
    var bad = !!res.querySelector('.bad'); res.classList.remove('flash'); void res.offsetWidth; res.classList.add('flash');
    if (bad) animate(res, { translateX: [0, -6, 6, -4, 4, 0], duration: 380, ease: 'outQuad' });
  }).observe(res, { childList: true });
  // rules table rows
  var tb = document.querySelector('#rules tbody');
  if (tb) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { io.disconnect(); animate(tb.children, { opacity: [0, 1], translateX: [-20, 0], duration: 600, delay: stagger(45), ease: 'outExpo' }); } });
    }, { threshold: 0.1 });
    new MutationObserver(function (m, ob) { if (tb.children.length) { ob.disconnect(); io.observe(tb); } }).observe(tb, { childList: true });
  }
})();
