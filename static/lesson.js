// Self-paced lessons: pieces that come in one at a time.
//
// A screen with id="mod-card" holds .mod-reveal pieces, each with data-after
// (milliseconds after Show me; with data-auto on #mod-card, after the page
// opens). With JavaScript, the pieces hide and a Show
// me button (#mod-show) appears in place of Next (#mod-next); pressing it
// brings each piece in at its moment, slowly enough to read, and then Next.
// Without JavaScript everything simply shows.
(function () {
  var card = document.getElementById('mod-card'), show = document.getElementById('mod-show'),
      next = document.getElementById('mod-next'), note = document.getElementById('mod-next-note');
  if (!card || !next) return;
  var parts = card.querySelectorAll('.mod-reveal');
  if (!parts.length) return;
  // data-auto: no Show me; the pieces come in on their own (a story sentence's
  // English, a few seconds after the sentence, so there's time to read it first)
  var auto = card.hasAttribute('data-auto');
  if (!auto && !show) return;
  card.classList.add('mod-js');
  next.hidden = true; if (note) note.hidden = true;
  function go() {
    if (show) show.hidden = true;
    var last = 0;
    Array.prototype.forEach.call(parts, function (p) {
      var at = Number(p.getAttribute('data-after') || 0);
      last = Math.max(last, at);
      setTimeout(function () {
        p.classList.add('in');
        p.scrollIntoView({block: 'nearest', behavior: 'smooth'});   // on a small screen, keep it in view
      }, at);
    });
    setTimeout(function () {
      next.hidden = false; if (note) note.hidden = false;
      next.focus({preventScroll: true});
      next.scrollIntoView({block: 'nearest', behavior: 'smooth'});
    }, last + (auto ? 800 : 1500));
  }
  if (auto) { go(); return; }
  show.hidden = false;
  show.focus({preventScroll: true});
  show.addEventListener('click', go);
})();

// A story sentence in a lesson: tap a word and its gloss pops up beside it,
// as in the Reader (static/reader.js, which this copies; that file also
// runs the Reader's questions, which a lesson asks on screens of its own).
(function () {
  var pop = document.getElementById('glosspop');
  var reader = document.getElementById('reader');
  if (!pop || !reader) return;
  var current = null, GAP = 10, EDGE = 8;
  function place(btn) {
    var r = btn.getBoundingClientRect();
    var w = pop.offsetWidth, h = pop.offsetHeight;
    var vw = document.documentElement.clientWidth, vh = window.innerHeight;
    var centre = r.left + r.width / 2;
    var left = Math.max(EDGE, Math.min(centre - w / 2, vw - w - EDGE));
    var below = r.bottom + GAP + h <= vh || r.top - GAP - h < 0;
    var top = below ? r.bottom + GAP : r.top - GAP - h;
    pop.style.left = (left + window.scrollX) + 'px';
    pop.style.top = (top + window.scrollY) + 'px';
    pop.classList.toggle('above', !below);
    pop.querySelector('.gp-arrow').style.left = Math.max(12, Math.min(centre - left, w - 12)) + 'px';
  }
  function show(btn) {
    if (current) current.classList.remove('on');
    current = btn;
    btn.classList.add('on');
    pop.querySelector('.gp-word').textContent = btn.textContent;
    pop.querySelector('.gp-gloss').textContent = btn.dataset.gloss || '(no gloss)';
    var note = pop.querySelector('.gp-note');
    note.textContent = btn.dataset.note || '';
    note.hidden = !btn.dataset.note;
    pop.hidden = false;
    place(btn);
  }
  function hide() {
    if (current) current.classList.remove('on');
    current = null;
    pop.hidden = true;
  }
  document.addEventListener('click', function (ev) {
    var btn = ev.target.closest('button.rw');
    if (btn && reader.contains(btn)) {
      if (btn === current) hide(); else show(btn);
      return;
    }
    if (ev.target.closest('.gp-close') || !ev.target.closest('#glosspop')) hide();
  });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') hide(); });
  window.addEventListener('resize', function () { if (current) place(current); });
})();
