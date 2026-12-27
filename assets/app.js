(function () {
  var head = document.getElementById('head');

  function onScroll() {
    if (window.scrollY > 40) head.classList.add('scrolled');
    else head.classList.remove('scrolled');
  }
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  var reveals = [].slice.call(document.querySelectorAll('.reveal'));
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add('in');
          io.unobserve(e.target);
        }
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: 0.06 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
  }

  var chips = [].slice.call(document.querySelectorAll('.chip'));
  var projects = [].slice.call(document.querySelectorAll('.proj'));
  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      chips.forEach(function (c) {
        c.classList.remove('is-on');
        c.setAttribute('aria-pressed', 'false');
      });
      chip.classList.add('is-on');
      chip.setAttribute('aria-pressed', 'true');
      var kind = chip.getAttribute('data-filter');
      projects.forEach(function (p) {
        var show = kind === 'all' || p.getAttribute('data-kind') === kind;
        if (show) {
          p.removeAttribute('hidden');
          p.classList.add('in');
        } else {
          p.setAttribute('hidden', '');
        }
      });
    });
    chip.setAttribute('aria-pressed', chip.classList.contains('is-on') ? 'true' : 'false');
  });
})();
