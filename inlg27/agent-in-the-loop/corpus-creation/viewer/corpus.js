/* A static browser: local File objects or files from a plain HTTP server. */
(() => {
  'use strict';
  const fold = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const hasCode = task => task.participants.some(paper => (paper.code_urls || []).length > 0);
  function parseTasks(text) {
    const ids = new Set();
    return text.split(/\r?\n/).flatMap((line, index) => {
      if (!line.trim()) return [];
      let task;
      try { task = JSON.parse(line); }
      catch { throw Error(`Invalid JSON on line ${index + 1} of shared_tasks.jsonl.`); }
      if (!task || typeof task.task_id !== 'string' || !task.task_id || !Array.isArray(task.participants)) {
        throw Error(`Invalid task on line ${index + 1}: task_id and participants are required.`);
      }
      if (!task.overview || typeof task.overview !== 'object' || !task.participants.every(p => p && typeof p === 'object')) {
        throw Error(`Invalid papers on line ${index + 1}.`);
      }
      if (ids.has(task.task_id)) throw Error(`Duplicate task_id on line ${index + 1}: ${task.task_id}`);
      ids.add(task.task_id);
      return [task];
    });
  }
  function searchText(task) {
    return fold([task.task_id, task.task_name, task.venue, task.parent_venue, task.field, task.year,
      ...[task.overview, ...task.participants].flatMap(p => [p.title, p.team_name, ...(p.authors || [])])].join(' '));
  }
  function filterTasks(tasks, options = {}) {
    const words = fold(options.query || '').split(/\s+/).filter(Boolean);
    return tasks.filter(task => {
      if (options.venue && (task.parent_venue || task.venue) !== options.venue) return false;
      if (options.field && task.field !== options.field) return false;
      if ((options.from || options.to) && !Number.isFinite(task.year)) return false;
      if (options.from && task.year < Number(options.from)) return false;
      if (options.to && task.year > Number(options.to)) return false;
      if (options.code && !hasCode(task)) return false;
      const haystack = task._search || searchText(task);
      return words.every(word => haystack.includes(word));
    });
  }
  function localPath(value) {
    if (typeof value !== 'string' || /[\\?#\x00-\x1f]/.test(value)) return null;
    const path = value.replace(/^(?:data\/)?final\//, '');
    // Only explicit corpus paths are accepted; intermediate extraction paths are private to the pipeline.
    if (path === value || !path || path.startsWith('/') || path.includes('%')) return null;
    if (path.split('/').some(part => !part || part === '.' || part === '..')) return null;
    return path;
  }
  function externalURL(value) {
    try { const url = new URL(value); return ['http:', 'https:'].includes(url.protocol) ? url.href : null; }
    catch { return null; }
  }
  function summarizeTasks(tasks) {
    const collections = new Map(), fields = new Map(), years = new Map();
    const summary = {tasks:tasks.length, papers:0, documents:tasks.length, figures:0, tables:0, codeTasks:0};
    const increment = (map, key) => map.set(key, (map.get(key) || 0) + 1);
    for (const task of tasks) {
      increment(collections, task.parent_venue || task.venue || 'Unknown');
      increment(fields, task.field || 'Unlabelled');
      if (Number.isFinite(task.year)) increment(years, task.year);
      summary.papers += task.participants.length;
      if (hasCode(task)) summary.codeTasks++;
      for (const paper of [task.overview, ...task.participants]) {
        summary.figures += Number(paper.n_figures) || 0;
        summary.tables += Number(paper.n_tables) || 0;
      }
    }
    summary.documents += summary.papers;
    const entries = map => [...map].map(([value,count]) => ({value,count}));
    const byCount = (a,b) => b.count - a.count || String(a.value).localeCompare(String(b.value));
    summary.collections = entries(collections).sort(byCount);
    summary.fields = entries(fields).sort(byCount);
    summary.years = entries(years).sort((a,b) => a.value - b.value);
    summary.firstYear = summary.years[0]?.value ?? null;
    summary.lastYear = summary.years.at(-1)?.value ?? null;
    return summary;
  }
  globalThis.Corpus = {parseTasks, filterTasks, localPath, externalURL, summarizeTasks};
  if (typeof document === 'undefined' || !document.querySelector('#workspace')) return;

  const $ = id => document.getElementById(id);
  const number = value => Number(value || 0).toLocaleString();
  const state = {tasks:[], source:null, task:null, paper:null, tab:'info', request:0, load:0, overviewScroll:0};
  const blobURLs = new Map();
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function button(text, className, action) {
    const node = el('button', className, text); node.type = 'button'; node.addEventListener('click', action); return node;
  }
  function link(text, href, className = '') {
    const node = el('a', className, text); node.href = href; node.target = '_blank'; node.rel = 'noopener noreferrer'; return node;
  }
  function publicLink(text, href, className = '') {
    const safe = externalURL(href); return safe ? link(text, safe, className) : null;
  }
  function append(node, ...children) { node.append(...children.filter(Boolean)); return node; }
  function notify(message, error = false) { $('notice').textContent = message; $('notice').classList.toggle('error', error); }
  function releaseURLs() { blobURLs.forEach(url => URL.revokeObjectURL(url)); blobURLs.clear(); }
  window.addEventListener('pagehide', releaseURLs);

  function folderSource(files) {
    const map = new Map();
    for (const file of files) {
      const parts = file.webkitRelativePath.split('/'); parts.shift();
      map.set(parts.join('/'), file);
    }
    if (!map.has('shared_tasks.jsonl')) throw Error('Choose the final folder itself — it must contain shared_tasks.jsonl directly inside it.');
    return {
      name: files[0].webkitRelativePath.split('/')[0],
      async text(path) { const file = map.get(path); if (!file) throw Error(`File not found in the selected folder: ${path}`); return file.text(); },
      async url(path) {
        const file = map.get(path); if (!file) throw Error(`File not found in the selected folder: ${path}`);
        if (!blobURLs.has(path)) {
          const ext = path.split('.').pop().toLowerCase();
          const type = ({pdf:'application/pdf', png:'image/png', jpg:'image/jpeg', jpeg:'image/jpeg', webp:'image/webp'})[ext] || 'text/plain';
          blobURLs.set(path, URL.createObjectURL(new Blob([file], {type})));
        }
        return blobURLs.get(path);
      },
      async list(dir) { return [...map.keys()].filter(path => path.startsWith(dir + '/') && !path.slice(dir.length + 1).includes('/')).sort(); }
    };
  }
  function httpSource() {
    const root = new URL('../data/final/', location.href);
    const urlFor = path => new URL(path.split('/').map(encodeURIComponent).join('/'), root).href;
    async function response(path) {
      const result = await fetch(urlFor(path));
      if (!result.ok) throw Error(`Could not read ${path} (HTTP ${result.status}).`);
      return result;
    }
    return {
      name:'data/final',
      async text(path) { return (await response(path)).text(); },
      async url(path) { return urlFor(path); },
      async list(dir) {
        const result = await response(dir + '/');
        if (!(result.headers.get('content-type') || '').includes('text/html')) throw Error('This server does not provide folder listings. Choose the final folder to view its assets.');
        const html = new DOMParser().parseFromString(await result.text(), 'text/html');
        const directoryURL = urlFor(dir + '/');
        const paths = [...html.querySelectorAll('a[href]')].flatMap(anchor => {
          const href = new URL(anchor.getAttribute('href'), directoryURL);
          if (!href.href.startsWith(directoryURL) || href.origin !== root.origin) return [];
          let name;
          try { name = decodeURIComponent(href.pathname.slice(new URL(directoryURL).pathname.length)); } catch { return []; }
          return name && !name.includes('/') && !href.search && !href.hash ? [dir + '/' + name] : [];
        });
        return [...new Set(paths)].sort();
      }
    };
  }

  async function loadSource(source) {
    const load = ++state.load;
    notify('Reading task metadata…');
    try {
      const tasks = parseTasks(await source.text('shared_tasks.jsonl'));
      if (load !== state.load) return;
      if (!tasks.length) throw Error('shared_tasks.jsonl contains no task records. Choose a populated final folder.');
      state.request++; releaseURLs(); state.source = source; state.tasks = tasks;
      tasks.forEach(task => { Object.defineProperty(task, '_search', {value:searchText(task)}); });
      $('source-name').textContent = `${source.name} · read only`;
      $('filters').reset();
      for (const [id, values] of [
        ['venue', tasks.map(t => t.parent_venue || t.venue)], ['field', tasks.map(t => t.field)],
        ['from', tasks.map(t => t.year)], ['to', tasks.map(t => t.year)]
      ]) {
        const select = $(id); while (select.options.length > 1) select.remove(1);
        [...new Set(values.filter(value => value !== null && value !== undefined && value !== ''))]
          .sort((a,b) => typeof a === 'number' ? a - b : String(a).localeCompare(String(b)))
          .forEach(value => select.add(new Option(String(value), String(value))));
      }
      const summary = summarizeTasks(tasks);
      $('overview-description').textContent = `${number(summary.tasks)} shared tasks across ${number(summary.collections.length)} collections${summary.firstYear === null ? '' : `, spanning ${summary.firstYear}–${summary.lastYear}`}. Start with the coverage below, then open a task to explore its papers.`;
      $('welcome').hidden = true;
      notify('Corpus loaded. Explore the overview or open a task to read its papers and assets.');
      state.task = null; renderTasks(); showRoute();
    } catch (error) { if (load === state.load) notify(error.message, true); }
  }
  $('folder').addEventListener('change', event => {
    if (!event.target.files.length) return;
    try { loadSource(folderSource(event.target.files)); } catch (error) { notify(error.message, true); }
    event.target.value = '';
  });
  $('open-folder').addEventListener('click', () => $('folder').click());
  $('open-folder-welcome').addEventListener('click', () => $('folder').click());
  document.querySelector('.skip').addEventListener('click', event => {
    event.preventDefault();
    $('main').focus();
    $('main').scrollIntoView({block:'start'});
  });
  function options() { return Object.fromEntries(['query','venue','field','from','to','code','sort'].map(id => [id, id === 'code' ? $(id).checked : $(id).value])); }
  $('filters').addEventListener('submit', event => event.preventDefault());
  let searchTimer;
  $('filters').addEventListener('input', () => { clearTimeout(searchTimer); searchTimer = setTimeout(renderTasks, 100); });
  $('reset-filters').addEventListener('click', () => { $('filters').reset(); renderTasks(); });

  function showRoute() {
    if (!state.source) return;
    const taskID = new URLSearchParams(location.hash.slice(1)).get('task');
    const details = taskID !== null;
    $('overview-page').hidden = details;
    $('detail-page').hidden = !details;
    if (details) {
      const task = state.tasks.find(item => item.task_id === taskID);
      if (!task) {
        state.task = null; state.request++;
        $('workspace').replaceChildren(append(el('div','empty'),el('h2','','Task not found'),el('p','','This task is not in the loaded corpus. Return to the overview or choose another final folder.')));
        $('detail-context').textContent = 'Unknown task';
        document.title = 'Task not found · Shared-task corpus';
      } else {
        selectTask(task);
        $('detail-context').textContent = `${task.parent_venue || task.venue || 'Task'} · ${task.year ?? 'Year unknown'}`;
        document.title = `${task.task_name || task.task_id} · Shared-task corpus`;
      }
      window.scrollTo(0,0);
      $('workspace').focus({preventScroll:true});
    } else {
      state.request++;
      document.title = 'Corpus overview · Shared-task corpus';
      window.scrollTo(0,state.overviewScroll);
    }
  }
  window.addEventListener('hashchange', showRoute);

  function renderSummary(tasks) {
    const summary = summarizeTasks(tasks);
    const counts = [[summary.tasks,'tasks'],[summary.papers,'participant papers'],[summary.collections.length,'collections'],[summary.figures,'figures'],[summary.tables,'tables'],[summary.codeTasks,'tasks with code links']];
    $('totals').replaceChildren(...counts.map(([count,label]) => append(el('span'),el('strong','',number(count)),document.createTextNode(' ' + label))));
    const breakdown = $('breakdown');
    breakdown.hidden = !tasks.length;
    if (!tasks.length) { breakdown.replaceChildren(); return; }
    function distribution(title, items, filter, limit) {
      const section = append(el('section','distribution'),el('h3','',title));
      const max = items[0]?.count || 1;
      const bars = el('div','distribution-bars');
      for (const {value,count} of items.slice(0,limit)) {
        const row = button('','distribution-row',() => { $(filter).value = value; renderTasks(); });
        row.setAttribute('aria-label',`Filter by ${value}: ${number(count)} tasks`);
        const track = el('span','bar-track');
        const fill = el('span','bar-fill'); fill.style.width = `${count / max * 100}%`; track.append(fill); track.setAttribute('aria-hidden','true');
        append(row,el('span','bar-label',value),track,el('span','bar-count',number(count))); bars.append(row);
      }
      append(section,bars);
      if (items.length > limit) append(section,el('p','chart-note',`Showing the ${limit} largest of ${items.length} collections. Use the collection filter above to see any collection.`));
      return section;
    }
    const fields = distribution('Research fields',summary.fields,'field',summary.fields.length);
    append(fields,el('p','chart-note','Counts describe the current selection. Click a field or collection to filter the overview.'));
    const timeline = append(el('section','timeline-section'),el('h3','','Tasks through the years'));
    const years = el('div','year-chart');
    const max = Math.max(...summary.years.map(item => item.count),1);
    if (summary.firstYear !== null) {
      for (let year = summary.firstYear; year <= summary.lastYear; year++) {
        const count = summary.years.find(item => item.value === year)?.count || 0;
        const column = button('','year-column',() => { $('from').value = year; $('to').value = year; renderTasks(); });
        column.disabled = !count;
        column.title = `${year}: ${number(count)} tasks`;
        column.setAttribute('aria-label',`Filter to ${year}: ${number(count)} tasks`);
        const track = el('span','year-track');
        const fill = el('span','year-fill'); fill.style.height = `${count / max * 100}%`;
        append(track,fill); track.setAttribute('aria-hidden','true');
        append(column,el('span','year-count',count || ''),track,el('span','year-label',year)); years.append(column);
      }
    }
    append(timeline,years,el('p','chart-note','Tasks by year of the shared task. Click a year to narrow the selection. Tasks with unknown years are excluded from this chart.'));
    breakdown.replaceChildren(distribution('Collections',summary.collections,'venue',8),fields,timeline);
  }

  function renderTasks() {
    if (!state.source) return;
    const opts = options();
    const tasks = filterTasks(state.tasks, opts);
    const comparators = {
      year:(a,b) => (b.year || 0) - (a.year || 0),
      name:(a,b) => (a.task_name || a.task_id).localeCompare(b.task_name || b.task_id),
      papers:(a,b) => b.participants.length - a.participants.length,
      coverage:(a,b) => (b.counts?.coverage_ratio ?? -Infinity) - (a.counts?.coverage_ratio ?? -Infinity)
    };
    tasks.sort((a,b) => comparators[opts.sort](a,b) || a.task_id.localeCompare(b.task_id));
    $('result-count').textContent = `${number(tasks.length)} of ${number(state.tasks.length)}`;
    renderSummary(tasks);
    if (!tasks.length) {
      const empty = append(el('div','empty small'),el('h3','','No matching tasks'),el('p','',Number(opts.from) > Number(opts.to) && opts.from && opts.to ? 'The start year must be earlier than the end year.' : 'Try a different search or reset the filters.'),button('Reset filters','button',() => $('reset-filters').click()));
      $('task-list').replaceChildren(empty);
      return;
    }
    const table = el('table','task-table');
    const caption = el('caption','sr-only','Shared tasks in the current selection. Open a task to explore its papers and assets.');
    const head = el('thead'), header = el('tr');
    ['Shared task','Collection','Year','Field','Participant papers','Code links'].forEach(text => {
      const th = el('th','',text); th.scope = 'col'; header.append(th);
    });
    head.append(header);
    const body = el('tbody');
    for (const task of tasks) {
      const row = el('tr');
      const taskLink = el('a','task-button',task.task_name || task.task_id);
      taskLink.href = '#task=' + encodeURIComponent(task.task_id); taskLink.dataset.task = task.task_id;
      taskLink.addEventListener('click',() => { state.overviewScroll = window.scrollY; });
      append(row,append(el('td','task-name'),taskLink),el('td','',task.parent_venue || task.venue || 'Unknown'),el('td','numeric',task.year ?? 'Unknown'),append(el('td'),el('span','tag',task.field || 'Unlabelled')),el('td','numeric',number(task.participants.length)),el('td','',hasCode(task) ? 'Available' : 'None recorded'));
      body.append(row);
    }
    append(table,caption,head,body);
    $('task-list').replaceChildren(table);
  }
  function fact(label, value, title) {
    const node = el('div','fact'); append(node,el('strong','',value === null || value === undefined ? 'Unknown' : String(value)));
    const text = el(title ? 'abbr' : 'span','',label); if (title) text.title = title;
    return append(node,text);
  }
  function selectTask(task) {
    state.request++; state.task = task;
    document.querySelectorAll('.task-button').forEach(node => node.setAttribute('aria-current',String(node.dataset.task === task.task_id)));
    const counts = task.counts || {};
    const header = el('header','task-header');
    append(header,append(el('div','tags'),el('span','tag',task.parent_venue || task.venue),el('span','tag',task.field || 'Unlabelled'),el('span','tag',task.year ?? 'Year unknown')),
      el('h2','',task.task_name || task.task_id),
      append(el('div','facts'),fact('participant papers',number(task.participants.length)),fact('reported teams',counts.teams_claimed_in_overview),fact('reported runs',counts.runs_claimed_in_overview),fact('paper / team ratio', counts.coverage_ratio == null ? null : Number(counts.coverage_ratio).toFixed(2), 'Available participant papers divided by teams reported in the overview. A ratio above 1 is possible; this is not a quality score.')),
      el('p','coverage-note','Reported counts come from the overview. Unknown means no count was extracted; the paper / team ratio can exceed 1.'),el('p','task-id',task.task_id));
    const toolbar = append(el('div','task-toolbar'),el('h3','','Papers & assets'),append(el('div','links'),publicLink('Official proceedings',task.source?.proceedings_url)));
    const list = el('nav','paper-list'); list.id = 'paper-list'; list.setAttribute('aria-label','Papers in this task');
    const reader = el('section','reader'); reader.id = 'reader'; reader.setAttribute('aria-label','Selected paper');
    const metadata = el('details','metadata'); append(metadata,el('summary','','Task metadata'),el('pre','',JSON.stringify(task,null,2)));
    $('workspace').replaceChildren(header,toolbar,append(el('div','reader-layout'),list,reader),metadata);
    $('workspace').scrollTop = 0;
    append(list,el('h4','','Organizer overview'));
    [task.overview, ...task.participants].forEach((paper,index) => {
      if (index === 1) append(list,el('h4','',`Participants · ${number(task.participants.length)}`));
      const node = button('','paper-button',() => selectPaper(paper,index)); node.dataset.index = index;
      append(node,el('strong','',paper.title || 'Untitled paper'),el('small','',index === 0 ? 'Organizer overview · target paper' : paper.team_name || 'Team not recorded'));
      append(list,node);
    });
    selectPaper(task.overview,0);
  }
  function selectPaper(paper,index) {
    state.paper = paper; state.tab = 'info'; state.request++;
    document.querySelectorAll('.paper-button').forEach(node => node.setAttribute('aria-current',String(Number(node.dataset.index) === index)));
    const actions = el('div','document-actions');
    append(actions,publicLink('Original paper',paper.paper_url || paper.pdf_url,'button'));
    const tabs = el('div','view-tabs'); tabs.setAttribute('aria-label','Paper views');
    const assetsCount = value => value == null ? '' : ` (${number(value)})`;
    for (const [id,label] of [['info','About'],['text','Text'],['pdf','PDF'],['figures','Figures' + assetsCount(paper.n_figures)],['tables','Tables' + assetsCount(paper.n_tables)]]) {
      const tab = button(label,'view-tab',() => showView(id)); tab.dataset.tab = id; tab.setAttribute('aria-pressed',String(id === 'info')); tabs.append(tab);
    }
    const preview = el('div','preview'); preview.id = 'preview'; preview.setAttribute('aria-live','polite');
    $('reader').replaceChildren(el('h3','',paper.title || 'Untitled paper'),el('p','authors',(paper.authors || []).join(' · ') || 'Authors not recorded'),actions,tabs,preview);
    showView('info');
  }
  function info(paper) {
    const dl = el('dl','document-info');
    const pairs = [
      ['Role',paper === state.task.overview ? 'Organizer overview (target)' : 'Participant paper (input)'],
      ['Team',paper.team_name || 'Not recorded'],['Text extraction',paper.text_source || 'Not recorded'],
      ['Grouping confidence',state.task.provenance?.confidence || 'Not recorded'],
      ['Figures',paper.n_figures ?? 'Unknown'],['Tables',paper.n_tables ?? 'Unknown']
    ];
    pairs.forEach(([label,value]) => append(dl,append(el('div'),el('dt','',label),el('dd','',value))));
    const content = append(el('div'),dl);
    if (paper === state.task.overview) append(content,el('p','coverage-note','This overview is the target answer for generation tasks. Participant papers provide the system inputs.'));
    const links = [];
    for (const url of paper.code_urls || []) links.push({kind:'Code',url});
    for (const item of paper.links || []) {
      if (typeof item === 'string') links.push({kind:'Related link',url:item});
      else if (item && item.url) links.push({kind:item.kind || item.type || 'Related link',url:item.url});
    }
    for (const url of paper.tira_refs || []) links.push({kind:'TIRA',url});
    append(content,el('h4','','Code & related links'));
    const ul = el('ul','artifact-list'); const seen = new Set();
    for (const item of links) {
      const href = externalURL(item.url); if (!href || seen.has(href)) continue; seen.add(href);
      append(ul,append(el('li'),link(`${item.kind}: ${href}`,href)));
    }
    append(content, seen.size ? ul : el('p','coverage-note','No code or related links recorded for this paper.'));
    if (seen.size) append(content,el('p','coverage-note','Links are recorded evidence; availability and repository ownership are not guaranteed.'));
    return content;
  }
  async function showView(tab) {
    const request = ++state.request;
    state.tab = tab;
    const paper = state.paper, source = state.source, preview = $('preview');
    document.querySelectorAll('.view-tab').forEach(node => node.setAttribute('aria-pressed',String(node.dataset.tab === tab)));
    preview.replaceChildren(el('p','load-status','Loading…')); preview.setAttribute('aria-busy','true');
    const current = () => request === state.request;
    try {
      let content;
      if (tab === 'info') content = info(paper);
      else if (tab === 'text' || tab === 'pdf') {
        const path = localPath(tab === 'text' ? paper.fulltext_path : paper.pdf_path);
        if (!path) throw Error(`No valid local ${tab === 'text' ? 'text' : 'PDF'} path was recorded for this paper.`);
        if (tab === 'text') content = el('pre','',await source.text(path));
        else {
          const url = await source.url(path);
          const iframe = el('iframe'); iframe.src = url; iframe.title = `PDF: ${paper.title || 'Selected paper'}`;
          content = append(el('div'),append(el('p','links'),link('Open PDF in a new tab',url)),iframe);
        }
      } else {
        const dir = localPath(paper[tab === 'figures' ? 'figures_dir' : 'tables_dir']);
        if (!dir) throw Error(`No valid local ${tab} directory was recorded for this paper.`);
        const files = await source.list(dir);
        if (!current()) return;
        content = el('div','gallery');
        const images = files.filter(path => /\.(png|jpe?g|webp|gif)$/i.test(path));
        for (const [index,path] of images.entries()) {
          const url = await source.url(path); if (!current()) return;
          const img = el('img'); img.src = url; img.loading = 'lazy'; img.alt = `${tab === 'figures' ? 'Figure' : 'Table'} asset ${index + 1} from ${paper.title || 'this paper'}`;
          img.addEventListener('error',() => { img.replaceWith(el('p','error-text',`Could not load ${path.split('/').pop()}. Open the PDF to inspect this asset.`)); });
          append(content,append(el('figure'),append(link('',url),img),el('figcaption','',path.split('/').pop())));
        }
        const extras = files.filter(path => !/\.(png|jpe?g|webp|gif)$/i.test(path));
        if (extras.length) {
          append(content,el('h4','','Other extracted files'));
          for (const path of extras) {
            const url = await source.url(path); if (!current()) return;
            append(content,link(path.split('/').pop(),url));
          }
        }
        if (!files.length) content = append(el('div','empty'),el('h3','',`No extracted ${tab}`),el('p','','You can still inspect the original PDF.'));
      }
      if (current()) { preview.replaceChildren(content); preview.classList.remove('loading'); void preview.offsetWidth; preview.classList.add('loading'); }
    } catch (error) {
      if (current()) preview.replaceChildren(append(el('div','empty'),el('h3','','Preview unavailable'),el('p','error-text',error.message),button('Try again','button',() => showView(tab))));
    } finally { if (current()) preview.setAttribute('aria-busy','false'); }
  }
  if (['http:','https:'].includes(location.protocol)) loadSource(httpSource());
})();
