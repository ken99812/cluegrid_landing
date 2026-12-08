// ClueGrid landing page: a small playable arrowword in the app's style, and the app's
// drifting letter tiles behind the page. The puzzle, keyboard and texts come from the
// page (<script id="puzzle-data">), one set per language (scripts/build-site.py).
(() => {
  'use strict';

  const D = JSON.parse(document.getElementById('puzzle-data').textContent);
  const T = D.t;
  const fmt = (s, vars) => s.replace(/\{(\w+)\}/g, (_, k) => String(vars[k]));

  // The puzzle: a frame (clue row on top, clue column on the left) around an N x N block
  // of letters whose rows and columns are all words.
  const SOLUTION = D.solution.map((w) => Array.from(w));
  const ACROSS = D.across;
  const DOWN = D.down;
  const N = SOLUTION.length;
  const ALPHABET = new Set(D.keys.join(''));
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const boardEl = document.getElementById('board');
  const statusEl = document.getElementById('status');
  const keysEl = document.getElementById('keys');
  const grid = Array.from({ length: N }, () => Array(N).fill(''));
  const cells = [];
  let cur = { r: 0, c: 0 };
  let dir = 'across';
  let solved = false;
  let introRunning = false;

  boardEl.style.setProperty('--n', String(N + 1));

  function clueCell(el, clue, d, index) {
    el.className += ' clue';
    el.dataset.dir = d;
    el.dataset.index = String(index);
    const label = d === 'across' ? T.acrossClue : T.downClue;
    if (clue.picture) {
      el.innerHTML = `<img src="${clue.picture}" alt="">`;
      el.setAttribute('aria-label', fmt(T.pictureClue, { clue: fmt(label, { clue: clue.text }) }));
    } else {
      el.textContent = clue.text;
      el.setAttribute('aria-label', fmt(label, { clue: clue.text }));
    }
    el.insertAdjacentHTML('beforeend', d === 'across' ? '<i class="arrow-r"></i>' : '<i class="arrow-d"></i>');
  }

  // Build the board once.
  for (let r = 0; r <= N; r++) {
    for (let c = 0; c <= N; c++) {
      const el = document.createElement('div');
      el.className = 'cell';
      el.setAttribute('role', 'gridcell');
      if (r === 0 && c === 0) {
        el.className += ' badge';
        el.innerHTML = `${T.level}<b>1</b>`;
        el.setAttribute('aria-label', `${T.level} 1`);
      } else if (r === 0) {
        clueCell(el, DOWN[c - 1], 'down', c - 1);
      } else if (c === 0) {
        clueCell(el, ACROSS[r - 1], 'across', r - 1);
      } else {
        el.className += ' letter';
        el.dataset.r = String(r - 1);
        el.dataset.c = String(c - 1);
        cells.push(el);
      }
      boardEl.appendChild(el);
    }
  }
  const cellAt = (r, c) => cells[r * N + c];

  // The on-screen keyboard (phones and tablets), the language's own.
  D.keys.forEach((row, i) => {
    const line = document.createElement('div');
    line.className = 'row';
    for (const ch of row) {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = ch;
      b.setAttribute('aria-label', ch);
      b.addEventListener('click', () => type(ch));
      line.appendChild(b);
    }
    if (i === D.keys.length - 1) {
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'wide';
      del.textContent = '⌫';
      del.setAttribute('aria-label', T.delete);
      del.addEventListener('click', erase);
      line.appendChild(del);
    }
    keysEl.appendChild(line);
  });

  const inWord = (r, c) => (dir === 'across' ? r === cur.r : c === cur.c);
  const wordRight = (d, i) =>
    Array.from({ length: N }, (_, k) => (d === 'across' ? grid[i][k] === SOLUTION[i][k] : grid[k][i] === SOLUTION[k][i])).every(Boolean);

  function render() {
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const el = cellAt(r, c);
        el.textContent = grid[r][c];
        const good = (wordRight('across', r) || wordRight('down', c)) && grid[r][c] !== '';
        el.classList.toggle('good', good);
        el.classList.toggle('cursor', !solved && r === cur.r && c === cur.c);
        el.classList.toggle('word', !solved && inWord(r, c));
        el.setAttribute('aria-label', fmt(grid[r][c] ? T.cellFilled : T.cellEmpty, { row: r + 1, col: c + 1, letter: grid[r][c] }));
      }
    }
    boardEl.querySelectorAll('.cell.clue').forEach((el) => {
      const on = !solved && el.dataset.dir === dir && Number(el.dataset.index) === (dir === 'across' ? cur.r : cur.c);
      el.classList.toggle('on', on);
    });
  }

  function say(text, win = false) {
    statusEl.textContent = text;
    statusEl.classList.toggle('win', win);
  }

  function clueText() {
    const clue = dir === 'across' ? ACROSS[cur.r] : DOWN[cur.c];
    return `${dir === 'across' ? T.across : T.down}: ${clue.text}`;
  }

  function checkSolved() {
    if (grid.every((row, r) => row.join('') === SOLUTION[r].join(''))) {
      solved = true;
      say(T.solved, true);
      render();
      return true;
    }
    return false;
  }

  function step(delta) {
    if (dir === 'across') cur.c = Math.min(N - 1, Math.max(0, cur.c + delta));
    else cur.r = Math.min(N - 1, Math.max(0, cur.r + delta));
  }

  function type(ch) {
    if (solved || introRunning) return;
    grid[cur.r][cur.c] = ch;
    const el = cellAt(cur.r, cur.c);
    if (!reduced) { el.classList.remove('pop'); void el.offsetWidth; el.classList.add('pop'); }
    if (!checkSolved()) {
      step(1);
      say(clueText());
      render();
    }
  }

  function erase() {
    if (solved || introRunning) return;
    if (grid[cur.r][cur.c] === '') step(-1);
    grid[cur.r][cur.c] = '';
    render();
  }

  function select(r, c) {
    if (solved || introRunning) return;
    if (r === cur.r && c === cur.c) dir = dir === 'across' ? 'down' : 'across';
    cur = { r, c };
    say(clueText());
    render();
  }

  // A key from a physical keyboard as a letter of this language: upper case by the
  // language's rules (Turkish i → İ), hiragana as katakana, accents dropped where the
  // language's letters have none (é → E in French).
  function letterOf(key) {
    if (Array.from(key).length !== 1) return null;
    let ch = key.toLocaleUpperCase(D.locale);
    const code = ch.codePointAt(0);
    if (code >= 0x3041 && code <= 0x3096) ch = String.fromCodePoint(code + 0x60);
    if (ALPHABET.has(ch)) return ch;
    const plain = ch.normalize('NFD').replace(/[̀-ͯ]/g, '');
    return ALPHABET.has(plain) ? plain : null;
  }

  boardEl.addEventListener('click', (e) => {
    const el = e.target.closest('.cell');
    if (!el) return;
    if (el.classList.contains('letter')) select(Number(el.dataset.r), Number(el.dataset.c));
    else if (el.classList.contains('clue') && !solved && !introRunning) {
      dir = el.dataset.dir;
      const i = Number(el.dataset.index);
      cur = dir === 'across' ? { r: i, c: 0 } : { r: 0, c: i };
      say(clueText());
      render();
    }
    boardEl.focus({ preventScroll: true });
  });

  boardEl.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || e.isComposing) return;
    const k = e.key;
    const letter = letterOf(k);
    if (letter) { type(letter); e.preventDefault(); }
    else if (k === 'Backspace') { erase(); e.preventDefault(); }
    else if (k === ' ') { dir = dir === 'across' ? 'down' : 'across'; say(clueText()); render(); e.preventDefault(); }
    else if (k.startsWith('Arrow') && !solved && !introRunning) {
      const d = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[k];
      cur = { r: Math.min(N - 1, Math.max(0, cur.r + d[0])), c: Math.min(N - 1, Math.max(0, cur.c + d[1])) };
      say(clueText());
      render();
      e.preventDefault();
    }
  });

  document.getElementById('hint').addEventListener('click', () => {
    if (solved || introRunning) return;
    // A hint fills the selected square, as Reveal letter does in the app.
    grid[cur.r][cur.c] = SOLUTION[cur.r][cur.c];
    if (!checkSolved()) { step(1); say(clueText()); render(); }
  });
  document.getElementById('reveal').addEventListener('click', () => {
    if (solved || introRunning) return;
    for (let k = 0; k < N; k++) {
      if (dir === 'across') grid[cur.r][k] = SOLUTION[cur.r][k];
      else grid[k][cur.c] = SOLUTION[k][cur.c];
    }
    if (!checkSolved()) { say(clueText()); render(); }
  });
  document.getElementById('restart').addEventListener('click', () => {
    if (introRunning) return;
    for (const row of grid) row.fill('');
    solved = false;
    cur = { r: 0, c: 0 };
    dir = 'across';
    say(T.start);
    render();
  });

  // The intro: the first across word types itself in, then it is the visitor's turn.
  function intro() {
    render();
    if (reduced) { say(T.start); return; }
    introRunning = true;
    say(`${T.across}: ${ACROSS[0].text}`);
    const word = SOLUTION[0];
    let i = 0;
    const tick = () => {
      if (i < word.length) {
        cur = { r: 0, c: i };
        grid[0][i] = word[i];
        render();
        const el = cellAt(0, i);
        el.classList.remove('pop'); void el.offsetWidth; el.classList.add('pop');
        i++;
        setTimeout(tick, 380);
      } else {
        introRunning = false;
        cur = { r: 1, c: 0 };
        say(fmt(T.yourTurn, { clue: `${T.across}: ${ACROSS[1].text}` }));
        render();
      }
    };
    setTimeout(tick, 700);
  }
  intro();

  // Drifting letter tiles behind the page, like the app's home screen.
  const canvas = document.getElementById('tiles');
  const ctx = canvas.getContext('2d');
  const LETTERS = Array.from(D.tiles);
  let tiles = [];
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = innerWidth * dpr;
    canvas.height = innerHeight * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const count = Math.round((innerWidth * innerHeight) / 52000) + 6;
    tiles = Array.from({ length: count }, (_, i) => ({
      x: Math.random() * innerWidth,
      y: Math.random() * innerHeight,
      s: 46 + Math.random() * 46,
      a: (Math.random() - 0.5) * 0.5,
      v: 0.12 + Math.random() * 0.22,
      ch: LETTERS[i % LETTERS.length],
    }));
  }
  function draw() {
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    if (!ctx.roundRect) return;
    for (const t of tiles) {
      ctx.save();
      ctx.translate(t.x, t.y);
      ctx.rotate(t.a);
      ctx.fillStyle = 'rgba(255,255,255,0.12)';
      const r = t.s * 0.2;
      ctx.beginPath();
      ctx.roundRect(-t.s / 2, -t.s / 2, t.s, t.s, r);
      ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,0.18)';
      ctx.font = `900 ${t.s * 0.56}px Nunito, 'Hiragino Maru Gothic ProN', 'Hiragino Sans', sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(t.ch, 0, t.s * 0.04);
      ctx.restore();
    }
  }
  function animate() {
    for (const t of tiles) {
      t.y -= t.v;
      if (t.y < -t.s) { t.y = innerHeight + t.s; t.x = Math.random() * innerWidth; }
    }
    draw();
    requestAnimationFrame(animate);
  }
  resize();
  addEventListener('resize', resize);
  if (reduced || !ctx.roundRect) draw();
  else requestAnimationFrame(animate);

  document.getElementById('year').textContent = String(new Date().getFullYear());

  // The language menu in the header.
  const langBtn = document.getElementById('lang-btn');
  const langMenu = document.getElementById('lang-menu');
  if (langBtn && langMenu) {
    const close = () => { langMenu.hidden = true; langBtn.setAttribute('aria-expanded', 'false'); };
    langBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const open = langMenu.hidden;
      langMenu.hidden = !open;
      langBtn.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('click', (e) => { if (!langMenu.contains(e.target)) close(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });
  }
})();
