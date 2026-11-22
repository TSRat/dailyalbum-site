(() => {
  'use strict';
  const scene = document.querySelector('.listening-scene');
  const art = scene?.querySelector('.scene-art');
  const vinyl = scene?.querySelector('.vinyl');
  const sheet = scene?.querySelector('.listening-sheet');
  const heading = scene?.querySelector('.scene-heading');
  if (!art || !vinyl || !sheet || !heading) return;

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
  const zh = document.documentElement.lang.startsWith('zh');
  const text = zh ? { start: '继续转动', stop: '暂停转动' }
    : { start: 'Resume rotation', stop: 'Pause rotation' };
  let requested = !reduced.matches;
  let visible = true;
  let pointerFrame = 0;
  const activeAnimations = new Set();
  let previousDocumentY = scrollY;
  document.body.dataset.scrollDirection = 'down';
  addEventListener('scroll', () => {
    if (Math.abs(scrollY - previousDocumentY) > .5) {
      document.body.dataset.scrollDirection = scrollY < previousDocumentY ? 'up' : 'down';
      previousDocumentY = scrollY;
    }
  }, { passive: true });
  const siteHeader = document.querySelector('.site-header');
  if (siteHeader) {
    const sizeHeader = () => document.body.style.setProperty('--site-header-height', `${siteHeader.offsetHeight}px`);
    sizeHeader();
    if ('ResizeObserver' in window) new ResizeObserver(sizeHeader).observe(siteHeader);
  }

  const tools = document.createElement('div');
  tools.className = 'scene-tools';
  const editionMark = heading.lastElementChild;
  if (editionMark) tools.append(editionMark);
  const control = document.createElement('button');
  control.type = 'button';
  control.className = 'record-control';
  control.setAttribute('aria-pressed', 'false');
  control.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path class="record-start" d="m9 6 9 6-9 6Z"/><path class="record-stop" d="M8.5 6v12m7-12v12"/></svg>';
  tools.append(control);
  heading.append(tools);
  document.body.classList.add('motion-enhanced');

  function animate(element, keyframes, options) {
    if (reduced.matches || typeof element.animate !== 'function') return;
    const animation = element.animate(keyframes, options);
    activeAnimations.add(animation);
    animation.finished.catch(() => {}).finally(() => activeAnimations.delete(animation));
    return animation;
  }

  function syncRecord() {
    vinyl.dataset.running = String(requested && visible && !document.hidden && !reduced.matches);
    control.setAttribute('aria-pressed', String(requested));
    control.setAttribute('aria-label', requested ? text.stop : text.start);
    control.title = requested ? text.stop : text.start;
  }
  function resetTilt() {
    if (pointerFrame) cancelAnimationFrame(pointerFrame);
    pointerFrame = 0;
    art.classList.remove('is-tilting');
    sheet.style.removeProperty('--sheet-rx');
    sheet.style.removeProperty('--sheet-ry');
    art.style.removeProperty('--art-x');
    art.style.removeProperty('--art-y');
  }

  control.addEventListener('click', () => {
    if (reduced.matches) return;
    requested = !requested;
    syncRecord();
    animate(sheet, [
      { transform: 'rotate(-6deg) translateY(0)' },
      { transform: 'rotate(-4.5deg) translateY(-4px)', offset: .4 },
      { transform: 'rotate(-6deg) translateY(0)' }
    ], { duration: 440, easing: 'cubic-bezier(.16, 1, .3, 1)' });
  });
  art.addEventListener('pointermove', event => {
    if (!finePointer.matches || reduced.matches || event.pointerType !== 'mouse') return;
    if (pointerFrame) cancelAnimationFrame(pointerFrame);
    pointerFrame = requestAnimationFrame(() => {
      pointerFrame = 0;
      const box = art.getBoundingClientRect();
      const x = Math.max(-.5, Math.min(.5, (event.clientX - box.left) / box.width - .5));
      const y = Math.max(-.5, Math.min(.5, (event.clientY - box.top) / box.height - .5));
      art.classList.add('is-tilting');
      sheet.style.setProperty('--sheet-rx', `${-y * 7}deg`);
      sheet.style.setProperty('--sheet-ry', `${x * 10}deg`);
      art.style.setProperty('--art-x', `${x * 18}px`);
      art.style.setProperty('--art-y', `${y * 14}px`);
    });
  });
  art.addEventListener('pointerleave', resetTilt);
  art.addEventListener('pointercancel', resetTilt);
  document.addEventListener('visibilitychange', () => {
    syncRecord();
    if (document.hidden) resetTilt();
  });
  reduced.addEventListener('change', () => {
    if (reduced.matches) {
      requested = false;
      resetTilt();
      for (const animation of activeAnimations) animation.cancel();
    }
    syncRecord();
  });
  finePointer.addEventListener('change', resetTilt);

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(entries => {
      visible = entries[0].isIntersecting;
      syncRecord();
    }, { threshold: .1 }).observe(art);
  }
  // Enhance ordinary anchors into an accessible view switcher. Without JS,
  // all three sections remain in document flow and the anchors still work.
  const library = document.querySelector('.library-section');
  if (library) {
    const tablist = library.querySelector('.library-tabs');
    const tabs = [...tablist.querySelectorAll('.library-tab')];
    const panels = tabs.map(tab => document.querySelector(tab.getAttribute('href')));
    tablist.setAttribute('role', 'tablist');
    const narrowLibrary = matchMedia('(max-width: 780px)');
    const orientTabs = () => tablist.setAttribute('aria-orientation', narrowLibrary.matches ? 'horizontal' : 'vertical');
    orientTabs();
    narrowLibrary.addEventListener('change', orientTabs);
    library.classList.add('library-enhanced');
    let currentView = -1;
    let panelAnimation = null;
    let navigatePinned = null;
    function selectView(index, focus = false, fromScroll = false, scrub = false) {
      if (!fromScroll && navigatePinned?.(index, focus)) return;
      if (index === currentView) {
        if (focus) tabs[index].focus({ preventScroll: true });
        return;
      }
      currentView = index;
      tabs.forEach((tab, i) => {
        tab.setAttribute('aria-selected', String(i === index));
        tab.tabIndex = i === index ? 0 : -1;
        panels[i].hidden = i !== index;
        panels[i].setAttribute('aria-hidden', String(i !== index));
        panels[i].inert = i !== index;
        panels[i].tabIndex = i === index ? 0 : -1;
      });
      if (focus) tabs[index].focus({ preventScroll: true });
      panelAnimation?.cancel();
      panelAnimation = scrub ? null : animate(panels[index], [{ opacity: .5, transform: 'translateY(12px)' },
        { opacity: 1, transform: 'translateY(0)' }], { duration: 260, easing: 'ease-out' });
    }
    tabs.forEach((tab, index) => {
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-controls', panels[index].id);
      panels[index].setAttribute('role', 'tabpanel');
      panels[index].setAttribute('aria-labelledby', tab.id);
      panels[index].tabIndex = 0;
      tab.addEventListener('click', event => { event.preventDefault(); selectView(index); });
      tab.addEventListener('keydown', event => {
        let next = index;
        if (['ArrowRight', 'ArrowDown'].includes(event.key)) next = (index + 1) % tabs.length;
        else if (['ArrowLeft', 'ArrowUp'].includes(event.key)) next = (index + tabs.length - 1) % tabs.length;
        else if (event.key === 'Home') next = 0;
        else if (event.key === 'End') next = tabs.length - 1;
        else if (event.key === ' ') { event.preventDefault(); selectView(index); return; }
        else return;
        event.preventDefault(); selectView(next, true);
      });
    });
    const hashIndex = panels.findIndex(panel => `#${panel.id}` === location.hash);
    selectView(hashIndex < 0 ? 0 : hashIndex);

    const track = document.createElement('div');
    track.className = 'library-pin-track';
    const viewport = document.createElement('div');
    viewport.className = 'library-pin-viewport';
    library.before(track);
    track.append(viewport);
    viewport.append(library);
    const endAnchor = document.createElement('div');
    endAnchor.id = 'library-end';
    endAnchor.setAttribute('aria-hidden', 'true');
    track.after(endAnchor);
    const nav = document.createElement('nav');
    nav.className = 'library-pin-nav shell';
    nav.setAttribute('aria-label', zh ? '专辑视图滚动控制' : 'Album view scroll controls');
    const hint = document.createElement('span');
    hint.className = 'pin-hint';
    hint.innerHTML = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M10 3v13m-5-5 5 5 5-5"/></svg>';
    hint.append(document.createTextNode(zh ? '向下滚动，切换视图' : 'Scroll to switch views'));
    const count = document.createElement('span');
    count.className = 'library-pin-count';
    count.setAttribute('aria-hidden', 'true');
    const skip = document.createElement('a');
    skip.href = '#library-end';
    skip.className = 'pin-skip';
    skip.textContent = zh ? '跳过' : 'Skip';
    nav.append(hint, count, skip);
    viewport.append(nav);

    let pinned = false;
    let bypass = false;
    let reachedAbove = false;
    let previousY = scrollY;
    let pinFrame = 0;
    let sizeFrame = 0;
    const clamp = value => Math.max(0, Math.min(1, value));
    const positionAt = value => {
      if (value <= .1) return 0;
      if (value < .46) return (value - .1) / .36;
      if (value <= .54) return 1;
      if (value < .9) return 1 + (value - .54) / .36;
      return 2;
    };
    const resetDistance = () => Math.max(innerHeight, viewport.clientHeight);
    function updateCounter() {
      track.dataset.step = String(currentView + 1);
      count.textContent = `0${currentView + 1} / 03`;
    }
    function showScrub(position) {
      panelAnimation?.cancel();
      panelAnimation = null;
      const index = Math.round(position);
      selectView(index, false, true, true);
      const distance = library.querySelector('.library-views').clientHeight + 24;
      panels.forEach((panel, i) => {
        const delta = i - position;
        panel.hidden = Math.abs(delta) >= 1;
        panel.style.transform = `translateY(${(delta * distance).toFixed(3)}px)`;
        panel.style.opacity = String(Math.max(0, 1 - Math.abs(delta)));
        panel.style.pointerEvents = i === currentView ? 'auto' : 'none';
      });
      track.dataset.position = position.toFixed(4);
      track.dataset.transition = 'scrub';
    }
    function renderPin() {
      pinFrame = 0;
      if (!pinned || document.hidden) return;
      if (!bypass) {
        const span = track.offsetHeight - viewport.offsetHeight;
        const progress = clamp(-track.getBoundingClientRect().top / Math.max(1, span));
        // Same continuous position mapping and reading holds as the ritual.
        const position = positionAt(progress);
        showScrub(position);
        track.dataset.progress = progress.toFixed(4);
      }
      updateCounter();
    }
    function startBypass(delta) {
      const beforeTop = viewport.getBoundingClientRect().top;
      const initialMove = Math.abs(beforeTop) < 1 ? delta : 0;
      bypass = true;
      reachedAbove = beforeTop >= resetDistance();
      track.classList.add('is-up-bypass');
      track.dataset.mode = 'up-bypass';
      showScrub(currentView);
      track.dataset.transition = 'bypass';
      const shift = viewport.getBoundingClientRect().top - beforeTop;
      if (Math.abs(shift + initialMove) > .5) scrollTo({ top: scrollY + shift + initialMove, behavior: 'instant' });
      reachedAbove = viewport.getBoundingClientRect().top >= resetDistance();
      previousY = scrollY;
    }
    function rearm() {
      bypass = false;
      reachedAbove = false;
      track.classList.remove('is-up-bypass');
      track.dataset.mode = 'pinned';
      renderPin();
    }
    function queuePin() {
      const delta = scrollY - previousY;
      if (Math.abs(delta) > .5) {
        previousY = scrollY;
        if (pinned) {
          if (delta < 0 && !bypass && track.getBoundingClientRect().top < innerHeight) startBypass(delta);
          else if (bypass) {
            const top = track.getBoundingClientRect().top;
            if (top >= resetDistance()) reachedAbove = true;
            if (delta > 0 && reachedAbove && top + delta >= 0) rearm();
          }
        }
      }
      if (!pinFrame) pinFrame = requestAnimationFrame(renderPin);
    }
    function disablePin() {
      pinned = false;
      track.classList.remove('is-pinned', 'is-up-bypass');
      track.dataset.mode = reduced.matches ? 'reduced-motion' : 'flow';
      nav.hidden = true;
      panels.forEach((panel, i) => {
        panel.style.removeProperty('transform');
        panel.style.removeProperty('opacity');
        panel.style.removeProperty('pointer-events');
        panel.hidden = i !== currentView;
      });
      track.removeAttribute('data-position');
    }
    function configurePin() {
      sizeFrame = 0;
      if (reduced.matches || innerHeight < 520 || !CSS.supports('position', 'sticky')) {
        disablePin(); return;
      }
      track.classList.add('is-pinned');
      track.classList.toggle('is-up-bypass', bypass);
      nav.hidden = false;
      // All panels share one grid cell; its intrinsic height is the tallest view.
      // The complete heading, controls and illustration must fit before pinning.
      if (library.querySelector('.library-inner').offsetHeight > viewport.clientHeight - 4) {
        disablePin(); return;
      }
      pinned = true;
      track.dataset.mode = bypass ? 'up-bypass' : 'pinned';
      previousY = scrollY;
      renderPin();
    }
    function queuePinSize() {
      if (!sizeFrame) sizeFrame = requestAnimationFrame(configurePin);
    }
    navigatePinned = (index, focus) => {
      if (!pinned) return false;
      if (bypass) rearm();
      const start = scrollY + track.getBoundingClientRect().top;
      const span = track.offsetHeight - viewport.offsetHeight;
      // Direct selection changes the fixed view immediately, without replaying
      // intermediate panels or treating the deliberate jump as upward browsing.
      scrollTo({ top: start + span * ([.05, .5, .95][index]), behavior: 'instant' });
      previousY = scrollY;
      showScrub(index);
      if (focus) tabs[index].focus({ preventScroll: true });
      updateCounter();
      return true;
    };
    addEventListener('scroll', queuePin, { passive: true });
    addEventListener('resize', queuePinSize);
    reduced.addEventListener('change', queuePinSize);
    document.addEventListener('visibilitychange', queuePin);
    if ('ResizeObserver' in window) {
      new ResizeObserver(queuePinSize).observe(library.querySelector('.library-inner'));
    }
    configurePin();
    if (document.fonts?.ready) document.fonts.ready.then(queuePinSize);
  }
  const readingSteps = [...document.querySelectorAll('.ritual-step')];
  let readingFrame = 0;
  function updateReading() {
    readingFrame = 0;
    for (const step of readingSteps) {
      let y = 0;
      for (let node = step; node; node = node.offsetParent) y += node.offsetTop;
      const read = reduced.matches ? 1 : Math.max(0, Math.min(1,
        (innerHeight * .82 - (y - scrollY)) / (step.offsetHeight + innerHeight * .18)));
      step.style.setProperty('--step-read', read.toFixed(4));
      step.dataset.reading = String(read > 0 && read < 1);
    }
  }
  function queueReading() {
    if (!readingFrame) readingFrame = requestAnimationFrame(updateReading);
  }
  addEventListener('scroll', queueReading, { passive: true });
  addEventListener('resize', queueReading);
  reduced.addEventListener('change', queueReading);
  document.addEventListener('visibilitychange', queueReading);
  updateReading();
  document.querySelectorAll('.faq-list details').forEach(details => {
    details.addEventListener('toggle', () => {
      if (details.open) animate(details.querySelector('p'), [
        { opacity: .3, transform: 'translateY(-5px)' },
        { opacity: 1, transform: 'translateY(0)' }
      ], { duration: 200, easing: 'ease-out' });
    });
  });
  syncRecord();
  // A single sleeve-and-record entrance; no content waits for a reveal.
  animate(vinyl, [
    { translate: '-30px 6px', opacity: .7 },
    { translate: '0 0', opacity: 1 }
  ], { duration: 850, easing: 'cubic-bezier(.16, 1, .3, 1)' });
  animate(sheet, [
    { transform: 'rotate(-2deg) translateY(12px)' },
    { transform: 'rotate(-6deg) translateY(0)' }
  ], { duration: 720, easing: 'cubic-bezier(.16, 1, .3, 1)' });
})();
