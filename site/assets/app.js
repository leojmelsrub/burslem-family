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
    const cards = Array.from(list.querySelectorAll('.post-card'));
    const empty = document.querySelector('.no-results');
    let active = 'all';

    function filter() {
      const query = search.value.trim().toLowerCase();
      for (const card of cards) {
        card.hidden = (active !== 'all' && active !== card.dataset.century)
          || !card.textContent.toLowerCase().includes(query);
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

  // Lifespans come from the menu, so every biography can place itself among the others.
  const lives = Array.from(menu.querySelectorAll('.menu-child[data-born]')).map(link => ({
    link,
    born: Number(link.dataset.born),
    died: Number(link.dataset.died),
    circa: link.hasAttribute('data-circa'),
    open: link.hasAttribute('data-open'),
    years: link.dataset.years
  }));
  const AXIS_START = 1650;
  const AXIS_SPAN = 280;
  const position = year => ((year - AXIS_START) / AXIS_SPAN * 100) + '%';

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
    const self = lives.find(life => life.link.classList.contains('is-active'));
    const header = article.querySelector('.bio-header');
    if (self && header) {
      const figure = document.createElement('figure');
      figure.className = 'life-scale';
      figure.setAttribute('aria-hidden', 'true');
      const track = document.createElement('div');
      track.className = 'life-scale-track';
      const rows = lives.length;
      lives.forEach((life, index) => {
        const bar = document.createElement('span');
        bar.className = 'life-scale-bar' + (life === self ? ' is-self' : '')
          + (life.open ? ' is-open' : '') + (life.circa ? ' is-circa' : '');
        bar.style.left = position(life.born);
        bar.style.width = ((life.died - life.born) / AXIS_SPAN * 100) + '%';
        bar.style.top = (6 + index * (44 / Math.max(1, rows - 1))) + 'px';
        track.append(bar);
      });
      const axis = document.createElement('div');
      axis.className = 'life-scale-axis';
      for (let year = AXIS_START; year < AXIS_START + AXIS_SPAN; year += 50) {
        const label = document.createElement('span');
        label.style.left = position(year);
        label.textContent = year;
        axis.append(label);
      }
      const caption = document.createElement('figcaption');
      caption.className = 'life-scale-caption';
      caption.textContent = 'This life in red, among the ' + (rows - 1) + ' other Burslems on this site.';
      figure.append(track, axis, caption);
      header.append(figure);
    }
    for (const link of article.querySelectorAll('.related a')) {
      const life = lives.find(entry => entry.link.pathname === link.pathname);
      if (life) link.dataset.years = life.years;
    }
    // A citation opens its source beside the text. Without popover support the link still jumps to the list.
    if ('popover' in HTMLElement.prototype) {
      const note = document.createElement('div');
      note.className = 'cite-note';
      note.popover = 'auto';
      note.tabIndex = -1;
      note.setAttribute('role', 'dialog');
      document.body.append(note);
      let opener;
      for (const link of article.querySelectorAll('.cite a')) {
        link.setAttribute('aria-haspopup', 'dialog');
        link.setAttribute('aria-expanded', 'false');
        link.addEventListener('click', event => {
          const source = document.getElementById(link.hash.slice(1));
          if (!source || event.metaKey || event.ctrlKey || event.shiftKey) return;
          event.preventDefault();
          if (note.matches(':popover-open')) note.hidePopover();
          const title = document.createElement('p');
          title.className = 'cite-note-title';
          title.textContent = link.getAttribute('aria-label');
          const more = document.createElement('a');
          more.className = 'cite-note-link';
          more.href = link.hash;
          more.textContent = 'See all sources';
          more.addEventListener('click', () => { opener = null; note.hidePopover(); });
          const parts = Array.from(source.querySelectorAll('.source-text, .source-note'), part => part.cloneNode(true));
          for (const cite of parts.flatMap(part => Array.from(part.querySelectorAll('.cite')))) cite.remove();
          note.replaceChildren(title, ...parts, more);
          note.setAttribute('aria-label', title.textContent);
          note.showPopover();
          opener = link;
          link.setAttribute('aria-expanded', 'true');
          const mark = link.getBoundingClientRect();
          const left = Math.max(16, Math.min(mark.left - 24, document.documentElement.clientWidth - note.offsetWidth - 16));
          const below = mark.bottom + 10;
          const fits = below + note.offsetHeight < innerHeight - 12;
          note.style.left = (left + scrollX) + 'px';
          note.style.top = (fits ? below : Math.max(nav.offsetHeight + 8, mark.top - note.offsetHeight - 10)) + scrollY + 'px';
          note.focus({ preventScroll: true });
        });
      }
      note.addEventListener('toggle', event => {
        if (event.newState === 'open') return;
        for (const link of article.querySelectorAll('.cite a[aria-expanded=true]')) {
          if (link !== opener || !note.matches(':popover-open')) link.setAttribute('aria-expanded', 'false');
        }
        if (opener && !note.matches(':popover-open') && (document.activeElement === document.body || note.contains(document.activeElement))) {
          opener.focus({ preventScroll: true });
        }
      });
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
