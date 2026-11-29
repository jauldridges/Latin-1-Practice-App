// Self-paced lessons: pieces that come in one at a time.
//
// A screen with id="mod-card" holds .mod-reveal pieces, each with data-after
// (milliseconds after Show me). With JavaScript, the pieces hide and a Show
// me button (#mod-show) appears in place of Next (#mod-next); pressing it
// brings each piece in at its moment, slowly enough to read, and then Next.
// Without JavaScript everything simply shows.
(function () {
  var card = document.getElementById('mod-card'), show = document.getElementById('mod-show'),
      next = document.getElementById('mod-next'), note = document.getElementById('mod-next-note');
  if (!card || !show || !next) return;
  var parts = card.querySelectorAll('.mod-reveal');
  if (!parts.length) return;
  card.classList.add('mod-js');
  show.hidden = false; next.hidden = true; if (note) note.hidden = true;
  show.focus({preventScroll: true});
  show.addEventListener('click', function () {
    show.hidden = true;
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
    }, last + 1500);
  });
})();
