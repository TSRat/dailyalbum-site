(() => {
  'use strict';
  const sections = [document.querySelector('.data-section'),
    document.querySelector('#questions'), document.querySelector('#release')];
  if (sections.some(section => !section)) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.createElement('div');
  root.className = 'end-pages';
  sections[0].before(root);
  const anchors = [];
  const pages = sections.map((section, index) => {
    const anchor = document.createElement('div');
    anchor.className = 'end-page-anchor';
    anchor.setAttribute('aria-hidden', 'true');
    const page = document.createElement('div');
    page.className = `end-page end-page-${index + 1}`;
    page.style.zIndex = String(index + 1);
    page.dataset.chapter = String(index + 1);
    root.append(anchor, page);
    page.append(section);
    anchors.push(anchor);
    return page;
  });
  const anchorY = index => scrollY + anchors[index].getBoundingClientRect().top;
  const show = (index, smooth) => {
    const y = anchorY(index);
    scrollTo({ top: y, behavior: smooth && !reduced.matches && y >= scrollY ? 'smooth' : 'instant' });
  };
  function measure() {
    pages.forEach(page => {
      const minimum = parseFloat(getComputedStyle(page).minHeight);
      page.classList.toggle('is-tall', page.scrollHeight > minimum + 2);
    });
  }
  // Oversized or expanded content reads in normal flow; it cannot be trapped
  // behind a fixed viewport. Short chapters still each occupy a whole page.
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(measure);
    sections.forEach(section => observer.observe(section));
  }
  addEventListener('resize', measure);
  pages.forEach((page, index) => {
    page.addEventListener('focusin', () => {
      const nextStart = index + 1 < pages.length ? anchorY(index + 1) : Infinity;
      if (scrollY >= nextStart - 1) show(index, false);
    });
  });
  for (const [index, section] of sections.entries()) {
    if (!section.id) continue;
    document.querySelectorAll(`a[href="#${section.id}"]`).forEach(link => {
      link.addEventListener('click', event => {
        event.preventDefault();
        history.pushState(null, '', `#${section.id}`);
        show(index, true);
      });
    });
  }
  measure();
})();
