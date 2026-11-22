(() => {
  'use strict';
  const section = document.querySelector('#ritual');
  const intro = section?.querySelector('.section-intro');
  const steps = section?.querySelector('.ritual-steps');
  const panels = [...(steps?.querySelectorAll('.ritual-step') || [])];
  if (!section || !intro || panels.length !== 3) return;

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const zh = document.documentElement.lang.startsWith('zh');
  const track = document.createElement('div');
  track.className = 'pin-track';
  const viewport = document.createElement('div');
  viewport.className = 'pin-viewport';
  section.before(track);
  track.append(viewport);
  viewport.append(section);

  const nav = document.createElement('nav');
  nav.className = 'pin-nav shell';
  nav.setAttribute('aria-label', zh ? '使用方式展示步骤' : 'Usage story steps');
  const hint = document.createElement('span');
  hint.className = 'pin-hint';
  hint.innerHTML = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M10 3v13m-5-5 5 5 5-5"/></svg>';
  hint.append(document.createTextNode(zh ? '向下滚动' : 'Scroll to explore'));
  const pages = document.createElement('div');
  pages.className = 'pin-pages';
  const controls = panels.map((panel, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'pin-page';
    const name = panel.querySelector('h3').textContent;
    button.setAttribute('aria-label', `${index + 1}. ${name}`);
    button.title = name;
    button.innerHTML = '<span aria-hidden="true"></span>';
    button.addEventListener('click', () => goTo(index));
    pages.append(button);
    return button;
  });
  const skip = document.createElement('a');
  skip.href = '#journal';
  skip.className = 'pin-skip';
  skip.textContent = zh ? '跳过' : 'Skip';
  nav.append(hint, pages, skip);
  viewport.append(nav);

  let enabled = false;
  let frame = 0;
  let configurationFrame = 0;
  let progress = 0;
  let previousY = scrollY;
  let bypass = false;
  let reachedAboveEntry = false;
  let current = 0;
  const clamp = value => Math.max(0, Math.min(1, value));
  const positionAt = value => {
    if (value <= .1) return 0;
    if (value < .46) return (value - .1) / .36;
    if (value <= .54) return 1;
    if (value < .9) return 1 + (value - .54) / .36;
    return 2;
  };
  const resetDistance = () => Math.max(innerHeight, viewport.clientHeight);

  function clearPanels() {
    for (const panel of panels) {
      panel.style.removeProperty('transform');
      panel.style.removeProperty('opacity');
      panel.style.removeProperty('pointer-events');
      panel.removeAttribute('aria-hidden');
      panel.inert = false;
    }
  }
  function disable() {
    enabled = false;
    track.classList.remove('is-pinned', 'is-measuring', 'is-up-bypass');
    track.dataset.mode = reduced.matches ? 'reduced-motion' : 'flow';
    steps.style.removeProperty('height');
    nav.hidden = true;
    clearPanels();
  }
  function showPosition(position) {
    current = Math.round(position);
    const distance = steps.clientHeight + 24;
    panels.forEach((panel, index) => {
      const delta = index - position;
      panel.style.transform = `translateY(calc(-50% + ${delta * distance}px))`;
      panel.style.opacity = String(Math.max(0, 1 - Math.abs(delta)));
      panel.style.pointerEvents = index === current ? 'auto' : 'none';
      panel.setAttribute('aria-hidden', String(index !== current));
      panel.inert = index !== current;
      controls[index].setAttribute('aria-current', index === current ? 'step' : 'false');
    });
    track.dataset.step = String(current + 1);
  }
  function render() {
    frame = 0;
    if (!enabled || document.hidden) return;
    if (bypass) {
      showPosition(current);
      return;
    }
    const span = track.offsetHeight - viewport.offsetHeight;
    progress = clamp(-track.getBoundingClientRect().top / Math.max(1, span));
    // Brief reading holds at the beginning, middle and end of the story.
    showPosition(positionAt(progress));
    track.dataset.progress = progress.toFixed(4);
    track.dataset.transition = 'scrub';
  }
  function startBypass() {
    // Keep the current page in the same place while removing its scrub runway.
    // Measuring again after layout also accounts for native scroll anchoring.
    const beforeTop = viewport.getBoundingClientRect().top;
    bypass = true;
    reachedAboveEntry = beforeTop >= resetDistance();
    track.classList.add('is-up-bypass');
    track.dataset.mode = 'up-bypass';
    track.dataset.transition = 'bypass';
    showPosition(current);
    const shift = viewport.getBoundingClientRect().top - beforeTop;
    if (Math.abs(shift) > .5) scrollTo({ top: scrollY + shift, behavior: 'instant' });
    previousY = scrollY;
  }
  function rearm() {
    bypass = false;
    reachedAboveEntry = false;
    track.classList.remove('is-up-bypass');
    track.dataset.mode = 'pinned';
    render();
  }
  function queue() {
    const delta = scrollY - previousY;
    if (Math.abs(delta) > .5) {
      previousY = scrollY;
      if (enabled) {
        if (delta < 0 && !bypass) startBypass();
        // Reversing direction within/below this page must remain ordinary flow.
        else if (bypass) {
          const top = track.getBoundingClientRect().top;
          if (top >= resetDistance()) reachedAboveEntry = true;
          if (delta > 0 && reachedAboveEntry && top + delta >= 0) rearm();
        }
      }
    }
    if (!frame) frame = requestAnimationFrame(render);
  }
  function configure() {
    configurationFrame = 0;
    disable();
    if (reduced.matches || innerHeight < 520 || !CSS.supports('position', 'sticky')) return;
    // Measure every panel in natural flow, at its pinned width and typography.
    // Absolute panels cannot establish the row's intrinsic size reliably.
    track.classList.add('is-pinned', 'is-measuring');
    nav.hidden = false;
    const style = getComputedStyle(section);
    const narrow = getComputedStyle(section).gridTemplateColumns.split(' ').length === 1;
    const padding = parseFloat(style.paddingTop) + parseFloat(style.paddingBottom);
    const room = viewport.clientHeight - padding - (narrow ? intro.offsetHeight + parseFloat(style.rowGap) : 0);
    const tallest = Math.max(...panels.map(panel => panel.offsetHeight));
    if (tallest + 20 > room || intro.offsetHeight > viewport.clientHeight - padding) {
      disable();
      return;
    }
    const ideal = Math.min(640, viewport.clientHeight * (narrow ? .36 : .56));
    const slotHeight = Math.min(room, Math.max(tallest + 24, ideal));
    steps.style.height = `${Math.floor(slotHeight)}px`;
    track.classList.remove('is-measuring');
    track.classList.toggle('is-up-bypass', bypass);
    enabled = true;
    track.dataset.mode = bypass ? 'up-bypass' : 'pinned';
    track.dataset.transition = bypass ? 'bypass' : 'scrub';
    render();
  }
  function queueConfiguration() {
    if (!configurationFrame) configurationFrame = requestAnimationFrame(configure);
  }
  function goTo(index) {
    if (!enabled) return;
    // An explicit step/section link can intentionally start a new pinned visit.
    if (bypass) rearm();
    const start = scrollY + track.getBoundingClientRect().top;
    const span = track.offsetHeight - viewport.offsetHeight;
    const target = index === 0 ? 0 : index === 2 ? 1 : .5;
    const y = start + span * target;
    const upward = y < scrollY;
    scrollTo({ top: y, behavior: upward ? 'instant' : 'smooth' });
    if (upward) previousY = scrollY;
  }
  document.querySelectorAll('a[href="#ritual"]').forEach(link => {
    link.addEventListener('click', event => {
      if (!enabled) return;
      event.preventDefault();
      history.pushState(null, '', '#ritual');
      goTo(0);
    });
  });
  addEventListener('scroll', queue, { passive: true });
  addEventListener('resize', queueConfiguration);
  reduced.addEventListener('change', queueConfiguration);
  document.addEventListener('visibilitychange', queue);
  configure();
  if (document.fonts?.ready) document.fonts.ready.then(queueConfiguration);
  if ('ResizeObserver' in window) {
    const sizes = new ResizeObserver(queueConfiguration);
    sizes.observe(intro);
    panels.forEach(panel => sizes.observe(panel.querySelector('.step-content') || panel));
  }
  new MutationObserver(queueConfiguration).observe(section, { childList: true, characterData: true, subtree: true });
})();
