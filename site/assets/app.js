(() => {
  const menu = document.querySelector('[data-menu]');
  const toggle = document.querySelector('[data-menu-toggle]');
  const scrim = document.querySelector('[data-menu-scrim]');
  const close = menu.querySelector('[data-menu-close]');
  const nav = document.querySelector('.nav');
  const search = document.querySelector('.search-input');
  const list = document.querySelector('[data-post-list]');
  const article = document.querySelector('.bio-theme');

  function setMenu(open) {
    if (open === menu.classList.contains('open')) return;
    menu.inert = !open;
    menu.classList.toggle('open', open);
    scrim.classList.toggle('open', open);
    document.body.classList.toggle('nav-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    (open ? close : toggle).focus({ preventScroll: true });
  }

  toggle.addEventListener('click', () => setMenu(true));
  close.addEventListener('click', () => setMenu(false));
  scrim.addEventListener('click', () => setMenu(false));
  menu.addEventListener('click', event => {
    if (event.target.closest('a')) setMenu(false);
  });
  menu.addEventListener('keydown', event => {
    if (event.key === 'Escape') setMenu(false);
    if (event.key !== 'Tab') return;
    const last = menu.querySelector('.nav-submit');
    if (event.shiftKey ? event.target === close : event.target === last) {
      event.preventDefault();
      (event.shiftKey ? last : close).focus();
    }
  });
  let start;
  menu.addEventListener('touchstart', event => { start = event.touches[0]; }, { passive: true });
  menu.addEventListener('touchend', event => {
    const end = event.changedTouches[0];
    if (start && start.clientX - end.clientX > 60 && Math.abs(start.clientY - end.clientY) < 50) {
      setMenu(false);
    }
  }, { passive: true });

  // Pages serves clean URLs, while the local static server uses filenames.
  const normalize = path => path.replace(/\/index\.html$/, '/').replace(/\.html$/, '');
  for (const link of menu.querySelectorAll('a')) {
    if (normalize(link.pathname) === normalize(location.pathname)) {
      link.classList.add('is-active');
      link.setAttribute('aria-current', 'page');
    }
  }

  search.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !search.value) search.blur();
    if (event.key === 'Enter' && !list && search.value.trim() && !event.isComposing) {
      location.assign('/index.html?q=' + encodeURIComponent(search.value.trim()));
    }
  });

  if (list) {
    const chips = document.querySelectorAll('.timeline-chip');
    const sections = new Map();
    const cards = Array.from(list.querySelectorAll('.post-card'));
    for (const card of cards) {
      const century = card.dataset.century;
      if (!sections.has(century)) {
        const section = document.createElement('section');
        section.id = 'century-' + century;
        section.className = 'century-group';
        const heading = document.createElement('h2');
        heading.className = 'century-title';
        heading.textContent = century;
        const group = document.createElement('div');
        group.className = 'post-list-group';
        section.append(heading, group);
        list.append(section);
        sections.set(century, group);
      }
      sections.get(century).append(card);
    }
    list.dataset.grouped = 'true';
    const empty = document.querySelector('.no-results');
    let active = 'all';

    function filter() {
      const query = search.value.trim().toLowerCase();
      for (const card of cards) {
        card.hidden = (active !== 'all' && active !== card.dataset.century)
          || !card.textContent.toLowerCase().includes(query);
      }
      for (const group of sections.values()) {
        group.parentElement.hidden = !group.querySelector('.post-card:not([hidden])');
      }
      for (const chip of chips) {
        const selected = chip.dataset.century === active;
        chip.classList.toggle('is-active', selected);
        chip.setAttribute('aria-pressed', String(selected));
      }
      empty.hidden = cards.some(card => !card.hidden);
      const url = new URL(location.href);
      if (query) url.searchParams.set('q', search.value);
      else url.searchParams.delete('q');
      if (url.href !== location.href) history.replaceState(null, '', url);
    }

    search.value = new URLSearchParams(location.search).get('q') || '';
    search.addEventListener('input', filter);
    for (const chip of chips) {
      chip.addEventListener('click', () => {
        active = chip.dataset.century;
        filter();
      });
    }
    empty.querySelector('button').addEventListener('click', () => {
      search.value = '';
      active = 'all';
      filter();
      search.focus();
    });
    filter();
  }

  if (article) {
    const headings = article.querySelectorAll('h2[id]');
    if (headings.length >= 3 && !article.querySelector('.toc')) {
      const toc = document.createElement('nav');
      toc.className = 'toc';
      toc.setAttribute('aria-label', 'On this page');
      const title = document.createElement('h2');
      title.textContent = 'On this page';
      const links = document.createElement('ul');
      for (const heading of headings) {
        const item = document.createElement('li');
        const link = document.createElement('a');
        link.href = '#' + heading.id;
        link.textContent = heading.textContent.trim();
        item.append(link);
        links.append(item);
      }
      toc.append(title, links);
      article.querySelector('.bio-header').after(toc);
    }
    const progress = document.createElement('div');
    progress.className = 'reading-progress';
    const bar = document.createElement('div');
    bar.className = 'bar';
    progress.append(bar);
    const back = document.createElement('button');
    back.className = 'back-to-top';
    back.textContent = 'Back to top';
    back.addEventListener('click', () => {
      const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: reduced ? 'instant' : 'smooth' });
    });
    document.body.append(progress, back);
    function readingPosition() {
      const height = document.documentElement.scrollHeight - innerHeight;
      bar.style.width = Math.max(0, Math.min(100, scrollY / Math.max(1, height) * 100)) + '%';
      back.hidden = scrollY <= 520;
    }
    window.addEventListener('scroll', readingPosition, { passive: true });
    window.addEventListener('resize', readingPosition);
    readingPosition();
  }

  function updateHeader() {
    nav.classList.toggle('scrolled', scrollY > 8);
    document.body.classList.toggle('nav-compact', scrollY > 120);
  }
  window.addEventListener('scroll', updateHeader, { passive: true });
  updateHeader();
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    navigator.serviceWorker.register('/sw.js').catch(error => console.warn('Offline cache unavailable', error));
  }
})();
