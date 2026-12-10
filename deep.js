/* Shared behaviour for deep-dive pages: code highlighting, pause buttons, animated terminal.
   Wrapped in an IIFE so pages can declare their own top-level helpers without clashes. */
(function () {
  const KW = /\b(async|await|var|void|return|new|public|private|protected|internal|static|readonly|sealed|const|using|foreach|for|while|do|if|else|try|catch|finally|throw|when|out|ref|in|is|not|bool|int|long|double|decimal|string|object|null|true|false|break|class|record|override|virtual|this|base|yield)\b/g;
  const TY = /\b([A-Z][A-Za-z0-9]*)\b(?!\s*\()/g;   // PascalCase identifiers that aren't method calls

  function highlightLine(line, yamlish) {
    let i = line.search(/(?<!:)\/\//);
    if (i < 0 && yamlish) {
      const h = line.search(/(^|\s)#(\s|$)/);
      if (h >= 0 && !/"[^"]*#[^"]*"/.test(line)) i = line.indexOf('#', h);
    }
    let code = i >= 0 ? line.slice(0, i) : line, cm = i >= 0 ? line.slice(i) : '';
    code = code.replace(/(\$?@?"[^"]*")/g, '\u0001$1\u0002')
               .replace(KW, '\u0003$1\u0004');
    if (!yamlish) code = code.replace(TY, (m0, w, off, s) => {
      // skip text inside string markers
      const before = s.slice(0, off);
      return (before.split('\u0001').length > before.split('\u0002').length) ? w : '\u0005' + w + '\u0004';
    });
    code = code.replace(/\u0001/g, '<span class="st">').replace(/\u0002/g, '</span>')
               .replace(/\u0003/g, '<span class="kw">').replace(/\u0005/g, '<span class="ty">').replace(/\u0004/g, '</span>');
    return code + (cm ? '<span class="cm">' + cm + '</span>' : '');
  }

  function init() {
    document.querySelectorAll('pre.hl, pre.yml').forEach(pre => {
      const yamlish = pre.classList.contains('yml');
      pre.innerHTML = pre.innerHTML.split('\n').map(l => highlightLine(l, yamlish)).join('\n');
    });
    document.querySelectorAll('pre.sh').forEach(pre => {
      pre.innerHTML = pre.innerHTML.split('\n').map(l =>
        l.startsWith('$ ') ? '<span class="sh-p">$</span>' + l.slice(1)
          : (l.trimStart().startsWith('# ') ? '<span class="cm">' + l + '</span>' : l)).join('\n');
    });
    document.querySelectorAll('[data-toggle]').forEach(b =>
      b.addEventListener('click', () => document.getElementById(b.dataset.toggle).classList.toggle('paused')));
  }

  /* Animated terminal: script = [['cmd'|'out'|'note', text]], <hot>…</hot> and <ok>…</ok> mark highlights */
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function fmt(kind, text) {
    const h = esc(text).replace(/&lt;hot&gt;/g, '<span class="sh-hot">').replace(/&lt;\/hot&gt;/g, '</span>')
                       .replace(/&lt;ok&gt;/g, '<span class="sh-ok">').replace(/&lt;\/ok&gt;/g, '</span>');
    if (kind === 'cmd') return '<span class="sh-p">' + h + '</span>\n';
    if (kind === 'note') return '<span class="note">' + h + '</span>\n';
    return '<span class="sh-o">' + h + '</span>\n\n';
  }
  function terminal(out, btn, script) {
    let timer = null;
    out.innerHTML = script.map(([k, t]) => fmt(k, t)).join('');
    btn.onclick = () => {
      clearTimeout(timer); out.innerHTML = ''; btn.textContent = '↺ Replay'; let i = 0;
      const next = () => {
        const old = out.querySelector('.cursor'); if (old) old.remove();
        if (i >= script.length) return;
        const [k, t] = script[i++];
        if (k === 'cmd') {
          let c = 0; const span = document.createElement('span'); span.className = 'sh-p'; out.appendChild(span);
          const cur = document.createElement('span'); cur.className = 'cursor'; cur.innerHTML = '&nbsp;';
          const type = () => {
            span.textContent = t.slice(0, ++c); out.appendChild(cur); out.scrollTop = out.scrollHeight;
            if (c < t.length) timer = setTimeout(type, 28); else { span.insertAdjacentText('beforeend', '\n'); timer = setTimeout(next, 400); }
          };
          type();
        } else {
          out.insertAdjacentHTML('beforeend', fmt(k, t)); out.scrollTop = out.scrollHeight;
          timer = setTimeout(next, k === 'note' ? 1000 : 1500);
        }
      };
      next();
    };
  }

  window.Deep = { terminal };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
