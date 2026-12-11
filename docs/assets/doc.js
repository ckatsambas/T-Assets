/* Document pages: headline reveal, section reveals, contents and rail tracking, reading progress. */
(() => {
  'use strict';
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  requestAnimationFrame(() => document.querySelector('.doc-hero h1').classList.add('in'));

  const io = new IntersectionObserver(entries => entries.forEach(en => {
    if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
  }), { threshold: 0.05, rootMargin: '0px 0px -5% 0px' });
  $$('.reveal').forEach(el => io.observe(el));

  const sections = $$('.doc > section');
  const tocLinks = $$('.toc a[href^="#s"]');
  const railLinks = $$('.rail__list a');
  const bar = document.querySelector('.rail__progress');
  const onScroll = () => {
    const h = document.documentElement;
    bar.style.setProperty('--p', (h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight)).toFixed(4));
    let cur = -1;
    sections.forEach((s, i) => { if (s.getBoundingClientRect().top < innerHeight * 0.35) cur = i; });
    tocLinks.forEach((a, i) => a.classList.toggle('is-active', i === cur));
    railLinks.forEach((a, i) => a.classList.toggle('is-active', i === cur + 1));
  };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();
})();
