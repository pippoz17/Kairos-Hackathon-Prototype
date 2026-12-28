/* A.I.'s View — dependency-free browser client for the working prototype. */
(() => {
  'use strict';

  const API = '/api';
  const state = {
    currentReport: null,
    isSample: false,
    jobId: null,
    pollCount: 0,
    savedCount: 0,
    currentFindingIndex: null,
    followupBusy: false,
  };

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const escapeHtml = (value = '') => String(value).replace(/[&<>"']/g, ch => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[ch]);
  const truncate = (value = '', limit = 150) => String(value).length > limit ? `${String(value).slice(0, limit).trim()}…` : String(value);
  const formatDate = value => {
    if (!value) return 'Date not available';
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? 'Date not available' : date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
  };
  const statusLabels = {
    supported: 'Supported',
    partially_supported: 'Partially supported',
    conflicting_evidence: 'Conflicting evidence',
    insufficient_evidence: 'Insufficient evidence',
  };
  const stageOrder = [
    ['understanding', 'Understanding your question'],
    ['searching', 'Searching for sources'],
    ['gathering', 'Gathering source information'],
    ['analysing', 'Analysing findings'],
    ['checking', 'Checking evidence associations'],
    ['preparing', 'Preparing your research brief'],
  ];

  async function api(path, options = {}) {
    const response = await fetch(`${API}${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    });
    const contentType = response.headers.get('content-type') || '';
    const body = contentType.includes('application/json') ? await response.json() : await response.text();
    if (!response.ok) {
      const message = typeof body === 'object' ? (body.detail || body.message || 'The request could not be completed.') : body;
      throw new Error(message);
    }
    return body;
  }

  function toast(message, kind = 'success') {
    const item = document.createElement('div');
    item.className = `toast ${kind === 'error' ? 'error' : ''}`;
    item.textContent = message;
    $('#toast-region').append(item);
    window.setTimeout(() => item.remove(), 4200);
  }

  function setView(name) {
    const viewName = name === 'new' ? 'home' : name;
    $$('.view').forEach(view => view.classList.toggle('active-view', view.id === `view-${viewName}`));
    $$('.nav-item').forEach(button => button.classList.toggle('active', button.dataset.view === name || (name === 'new' && button.dataset.view === 'new')));
    const names = { home: 'Home', new: 'New investigation', library: 'My research', about: 'About', progress: 'Investigation in progress', results: 'Research brief' };
    $('#breadcrumb-current').textContent = names[name] || 'Home';
    $('#sidebar').classList.remove('mobile-open');
    if (name === 'library') loadLibrary();
    if (name === 'new') window.setTimeout(() => $('#research-question').focus(), 120);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function updateQuestionCount() {
    const length = $('#research-question').value.length;
    $('#question-count').textContent = `${length} / 500`;
  }

  function addSetupNotice(health) {
    let notice = $('#setup-notice');
    if (!notice) {
      notice = document.createElement('div');
      notice.id = 'setup-notice';
      notice.className = 'setup-notice';
      $('#research-entry').insertBefore(notice, $('#research-form'));
    }
    if (health.research_ready) {
      notice.hidden = true;
      $('#system-status').textContent = 'Live research ready';
      $('#system-status').previousElementSibling.style.background = 'var(--lime)';
    } else {
      const missing = (health.missing_configuration || []).join(' and ');
      const parts = [];
      if (missing) parts.push(`add ${escapeHtml(missing)} to <code>backend/.env</code>`);
      if (!health.sdk_installed) parts.push('install the backend requirements with <code>pip install -r requirements.txt</code>');
      notice.hidden = false;
      notice.innerHTML = `<span class="setup-icon">ⓘ</span><span><strong>Live research setup is incomplete.</strong> ${parts.join(' and ')}. The sample preview works without live API credentials.</span>`;
      $('#system-status').textContent = 'Setup required';
      $('#system-status').previousElementSibling.style.background = '#f5c96d';
    }
  }

  async function checkHealth() {
    try {
      const health = await api('/health');
      addSetupNotice(health);
    } catch {
      $('#system-status').textContent = 'Backend unavailable';
      $('#system-status').previousElementSibling.style.background = 'var(--danger)';
      toast('The application API is unavailable. Start the backend from the backend folder.', 'error');
    }
  }

  function renderProgress(stage, message) {
    const index = Math.max(0, stageOrder.findIndex(item => item[0] === stage));
    $('#stage-list').innerHTML = stageOrder.map(([key, label], i) => {
      const className = i < index ? 'done' : i === index ? 'current' : '';
      const marker = i < index ? '✓' : i === index ? '•' : String(i + 1).padStart(2, '0');
      return `<div class="stage-item ${className}"><span class="stage-check">${marker}</span><span>${escapeHtml(label)}</span></div>`;
    }).join('');
    $('#progress-stage-label').textContent = stageOrder[index]?.[1] || 'Working';
    $('#progress-message').textContent = message || stageOrder[index]?.[1] || 'Working…';
  }

  async function startInvestigation(question) {
    const cleaned = question.trim();
    if (cleaned.length < 12) {
      toast('Please enter a research question with at least 12 characters.', 'error');
      return;
    }
    $('#start-btn').disabled = true;
    try {
      const result = await api('/research', { method: 'POST', body: JSON.stringify({ question: cleaned }) });
      state.jobId = result.job_id;
      state.pollCount = 0;
      $('#progress-question').textContent = cleaned;
      renderProgress(result.stage, result.message);
      setView('progress');
      pollResearch();
    } catch (error) {
      toast(error.message, 'error');
    } finally {
      $('#start-btn').disabled = false;
    }
  }

  async function pollResearch() {
    if (!state.jobId) return;
    try {
      const job = await api(`/research/${encodeURIComponent(state.jobId)}`);
      renderProgress(job.stage, job.message);
      state.pollCount += 1;
      if (job.status === 'completed' && job.investigation_id) {
        const report = await api(`/investigations/${encodeURIComponent(job.investigation_id)}`);
        state.currentReport = report;
        state.isSample = false;
        renderResults(report, false);
        await refreshSavedCount();
        setView('results');
        return;
      }
      if (job.status === 'failed') {
        toast(job.error || 'The investigation could not be completed.', 'error');
        setView('home');
        return;
      }
      if (state.pollCount > 240) {
        toast('This investigation is taking longer than expected. Check your API provider status and retry.', 'error');
        setView('home');
        return;
      }
      window.setTimeout(pollResearch, 900);
    } catch (error) {
      toast(error.message, 'error');
      setView('home');
    }
  }

  function sampleReport() {
    return {
      id: 'sample-preview',
      question: 'Can colleges reduce electricity consumption without expensive infrastructure?',
      title: 'Campus energy use: an illustrative preview',
      executive_summary: 'This is a guided preview of how A.I.’s View organises a research brief. The claims, passages, and source labels below are fictional interface examples only. They were not retrieved from the web, analysed by Gemini, or verified. Run a live investigation with configured API keys to see real source material.',
      findings: [
        {
          claim: 'Operational changes can be explored before investing in new equipment.',
          status: 'partially_supported',
          explanation: 'Preview explanation: a live investigation would connect this claim to retrieved sources and show which parts are directly supported. This text is illustrative and must not be used as factual evidence.',
          supporting_source_ids: ['preview_1'], conflicting_source_ids: [],
          evidence_quotes: [{ source_id: 'preview_1', relation: 'supports', quote: '[Illustrative excerpt: an example passage from a source would appear here.]' }],
        },
        {
          claim: 'The available material may not establish the cost of every proposed measure.',
          status: 'insufficient_evidence',
          explanation: 'Preview explanation: when retrieved sources do not provide enough detail, the Evidence Lens should make that gap visible rather than filling it with an estimate.',
          supporting_source_ids: [], conflicting_source_ids: [], evidence_quotes: [],
        },
        {
          claim: 'Different sources may describe the impact of a measure differently.',
          status: 'conflicting_evidence',
          explanation: 'Preview explanation: a real conflict label requires passages that materially disagree. This card only demonstrates how a conflicting-evidence finding looks.',
          supporting_source_ids: ['preview_1'], conflicting_source_ids: ['preview_2'],
          evidence_quotes: [
            { source_id: 'preview_1', relation: 'supports', quote: '[Illustrative supporting passage — sample content only.]' },
            { source_id: 'preview_2', relation: 'contradicts', quote: '[Illustrative contrasting passage — sample content only.]' },
          ],
        },
      ],
      sources: [
        { id: 'preview_1', title: 'Illustrative source A', domain: 'sample preview', url: '', description: 'Example source card showing where a title and description from live search will appear.', content: '[Illustrative source content. Not retrieved from a real website.]', content_retrieved: false, retrieved_at: null },
        { id: 'preview_2', title: 'Illustrative source B', domain: 'sample preview', url: '', description: 'Example source card for demonstrating source comparison.', content: '[Illustrative source content. Not retrieved from a real website.]', content_retrieved: false, retrieved_at: null },
      ],
      limitations: ['This entire investigation is a fictional interface preview, not live research.', 'No web search or AI analysis was performed.', 'Replace these examples with a live investigation before using findings in a presentation or decision.'],
      follow_up_questions: ['What information is still missing?', 'How would two sources be compared?'],
      followups: [],
      is_saved: false,
      created_at: new Date().toISOString(),
    };
  }

  function renderResults(report, isSample) {
    state.currentReport = report;
    state.isSample = isSample;
    $('#result-title').textContent = report.title || 'Research findings';
    $('#result-question').textContent = report.question;
    $('#result-summary').textContent = report.executive_summary;
    $('#result-kind').textContent = isSample ? 'ILLUSTRATIVE PREVIEW' : 'LIVE RESEARCH';
    $('#result-kind').classList.toggle('sample', isSample);
    $('#save-btn').hidden = isSample;
    $('#export-btn').hidden = isSample;
    $('#save-btn').textContent = report.is_saved ? 'Saved ✓' : 'Save investigation ＋';
    $('#save-btn').disabled = !!report.is_saved;

    const statuses = report.findings || [];
    const sources = report.sources || [];
    const supported = statuses.filter(item => item.status === 'supported').length;
    const conflicting = statuses.filter(item => item.status === 'conflicting_evidence').length;
    $('#results-meta').innerHTML = `<span><b>${sources.length}</b> source${sources.length === 1 ? '' : 's'} collected</span><span><b>${statuses.length}</b> findings</span><span><b>${supported}</b> supported</span><span><b>${conflicting}</b> with conflicts</span><span>${isSample ? 'Illustrative preview' : `Created ${formatDate(report.created_at)}`}</span>`;
    $('#source-count').textContent = String(sources.length);

    $('#findings-list').innerHTML = statuses.map((finding, index) => {
      const quotes = finding.evidence_quotes || [];
      const badge = statusLabels[finding.status] || finding.status;
      return `<article class="finding-card">
        <div class="finding-card-top"><span class="finding-index">${String(index + 1).padStart(2, '0')}</span><div class="finding-main"><span class="status-pill status-${escapeHtml(finding.status)}">${escapeHtml(badge)}</span><h3>${escapeHtml(finding.claim)}</h3></div></div>
        <p class="finding-explanation">${escapeHtml(finding.explanation)}</p>
        <div class="finding-footer"><span class="evidence-count">${quotes.length ? `${quotes.length} inspectable passage${quotes.length === 1 ? '' : 's'}` : 'No verified passage attached'}</span><button class="inspect-btn" data-inspect="${index}">Inspect evidence ↗</button></div>
      </article>`;
    }).join('') || '<div class="empty-library">No findings were returned for this investigation.</div>';

    $('#sources-list').innerHTML = sources.map(source => {
      const safeUrl = source.url && /^https?:\/\//i.test(source.url) ? source.url : '';
      const title = safeUrl ? `<a class="source-title" href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer">${escapeHtml(source.title)} ↗</a>` : `<span class="source-title">${escapeHtml(source.title)}</span>`;
      const published = source.published_date ? ` · Published ${escapeHtml(source.published_date)}` : '';
      return `<article class="source-item"><div class="source-domain">${escapeHtml(source.domain || 'unknown domain')}</div>${title}<p class="source-description">${escapeHtml(truncate(source.description || source.content || '', 132))}</p><span class="source-state">${source.content_retrieved ? 'PAGE CONTENT RETRIEVED' : 'SEARCH EXCERPT ONLY'}${published}</span></article>`;
    }).join('') || '<div class="empty-library">No sources available.</div>';

    const limitations = report.limitations || [];
    $('#limitations-list').innerHTML = limitations.map(item => `<li>${escapeHtml(item)}</li>`).join('') || '<li>Evidence assessments are AI-assisted and should be reviewed in context.</li>';
    $('#limitations-panel').hidden = limitations.length === 0;

    const suggestions = report.follow_up_questions || [];
    $('#followup-suggestions').innerHTML = suggestions.map(item => `<button type="button" data-followup-suggestion="${escapeHtml(item)}">${escapeHtml(item)}</button>`).join('');
    $('#followup-thread').innerHTML = (report.followups || []).map(renderFollowup).join('');
    $('#followup-form').hidden = isSample;
    $('#followup-suggestions').hidden = isSample || !suggestions.length;
    if (isSample) {
      $('#followup-thread').innerHTML = '<div class="no-evidence">Follow-up questions are available on live investigations and use only the source material already retrieved.</div>';
    }
  }

  function renderFollowup(item) {
    const citations = (item.citations || []).map(citation => {
      const source = (state.currentReport?.sources || []).find(s => s.id === citation.source_id);
      return source ? `<span>${escapeHtml(source.title)}</span>` : '';
    }).join(' · ');
    return `<article class="followup-entry"><div class="follow-q">${escapeHtml(item.question)}</div><p>${escapeHtml(item.answer)}</p>${citations ? `<div class="followup-cites">Evidence: ${citations}</div>` : ''}</article>`;
  }

  function openEvidence(index) {
    const report = state.currentReport;
    const finding = report?.findings?.[index];
    if (!finding) return;
    state.currentFindingIndex = index;
    const sourceMap = new Map((report.sources || []).map(source => [source.id, source]));
    const quotes = finding.evidence_quotes || [];
    let content = `<span class="status-pill status-${escapeHtml(finding.status)}">${escapeHtml(statusLabels[finding.status] || finding.status)}</span><h4 class="drawer-claim">${escapeHtml(finding.claim)}</h4><p class="drawer-explanation">${escapeHtml(finding.explanation)}</p>`;
    if (!quotes.length) {
      content += '<div class="no-evidence">No source passage passed the evidence checks for this finding. It is intentionally shown without a supporting quotation.</div>';
    } else {
      content += quotes.map(item => {
        const source = sourceMap.get(item.source_id);
        if (!source) return '';
        const relation = item.relation === 'contradicts' ? 'CONTRASTING PASSAGE' : 'SUPPORTING PASSAGE';
        const link = source.url && /^https?:\/\//i.test(source.url) ? `<a href="${escapeHtml(source.url)}" target="_blank" rel="noopener noreferrer">Open original source ↗</a>` : '<small>Illustrative preview content — no original source URL.</small>';
        return `<section class="drawer-evidence"><div class="relation ${item.relation === 'contradicts' ? 'contradicts' : ''}">${relation}</div><blockquote>“${escapeHtml(item.quote)}”</blockquote><strong class="source-title">${escapeHtml(source.title)}</strong><small>${escapeHtml(source.domain || 'Preview source')}</small>${link}</section>`;
      }).join('');
    }
    $('#drawer-content').innerHTML = content;
    $('#evidence-drawer').setAttribute('aria-hidden', 'false');
    document.body.classList.add('drawer-open');
  }

  function closeEvidence() {
    document.body.classList.remove('drawer-open');
    $('#evidence-drawer').setAttribute('aria-hidden', 'true');
  }

  async function refreshSavedCount() {
    try {
      const saved = await api('/investigations');
      state.savedCount = saved.length;
      $('#saved-count').textContent = String(saved.length);
      return saved;
    } catch { return []; }
  }

  async function loadRecent() {
    const items = await refreshSavedCount();
    const target = $('#recent-list');
    if (!items.length) {
      target.innerHTML = '<div class="empty-inline"><span class="empty-symbol">⌁</span><div><strong>Your research will live here.</strong><p>Save an investigation to return to it later.</p></div></div>';
      return;
    }
    target.innerHTML = items.slice(0, 3).map(item => `<article class="recent-card"><div><strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(formatDate(item.created_at))} · ${item.sources.length} sources</small></div><button class="recent-open" data-open-id="${escapeHtml(item.id)}">Open brief ↗</button></article>`).join('');
  }

  async function loadLibrary() {
    const target = $('#library-list');
    target.innerHTML = '<div class="loading-library"><span class="spinner"></span> Loading saved investigations…</div>';
    try {
      const items = await api('/investigations');
      state.savedCount = items.length;
      $('#saved-count').textContent = String(items.length);
      if (!items.length) {
        target.innerHTML = '<div class="empty-library"><span class="empty-symbol">⌁</span><div><strong>No saved investigations yet.</strong><br />Complete a live investigation and save it to build your research library.</div></div>';
        return;
      }
      target.innerHTML = items.map(item => `<article class="library-card"><div><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.question)}<br />${escapeHtml(formatDate(item.created_at))} · ${item.sources.length} sources · ${item.findings.length} findings</p></div><div class="library-card-actions"><button class="recent-open" data-open-id="${escapeHtml(item.id)}">Open ↗</button><button class="icon-btn" data-delete-id="${escapeHtml(item.id)}" aria-label="Delete investigation">×</button></div></article>`).join('');
    } catch (error) {
      target.innerHTML = `<div class="empty-library">${escapeHtml(error.message)}</div>`;
    }
  }

  async function openInvestigation(id) {
    try {
      const report = await api(`/investigations/${encodeURIComponent(id)}`);
      renderResults(report, false);
      setView('results');
    } catch (error) {
      toast(error.message, 'error');
    }
  }

  async function saveCurrent() {
    if (!state.currentReport || state.isSample) return;
    try {
      await api(`/investigations/${encodeURIComponent(state.currentReport.id)}/save`, { method: 'POST' });
      state.currentReport.is_saved = true;
      $('#save-btn').textContent = 'Saved ✓';
      $('#save-btn').disabled = true;
      await loadRecent();
      toast('Your investigation is saved.');
    } catch (error) { toast(error.message, 'error'); }
  }

  async function deleteInvestigation(id) {
    if (!window.confirm('Delete this saved investigation? This cannot be undone.')) return;
    try {
      await api(`/investigations/${encodeURIComponent(id)}`, { method: 'DELETE' });
      toast('Investigation deleted.');
      await loadLibrary();
      await loadRecent();
    } catch (error) { toast(error.message, 'error'); }
  }

  async function submitFollowup(question) {
    if (!state.currentReport || state.isSample || state.followupBusy) return;
    const cleaned = question.trim();
    if (cleaned.length < 5) return;
    state.followupBusy = true;
    const button = $('#followup-form button');
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Looking…';
    try {
      const answer = await api(`/investigations/${encodeURIComponent(state.currentReport.id)}/follow-up`, {
        method: 'POST', body: JSON.stringify({ question: cleaned }),
      });
      state.currentReport.followups = [...(state.currentReport.followups || []), answer];
      $('#followup-thread').innerHTML = state.currentReport.followups.map(renderFollowup).join('');
      $('#followup-question').value = '';
    } catch (error) { toast(error.message, 'error'); }
    finally {
      state.followupBusy = false;
      button.disabled = false;
      button.innerHTML = 'Ask follow-up <span>↗</span>';
    }
  }

  // Navigation and page actions.
  $$('.nav-item, [data-view]').forEach(button => button.addEventListener('click', () => setView(button.dataset.view)));
  $('#mobile-menu').addEventListener('click', () => $('#sidebar').classList.toggle('mobile-open'));
  $('#research-question').addEventListener('input', updateQuestionCount);
  $('#research-form').addEventListener('submit', event => {
    event.preventDefault();
    startInvestigation($('#research-question').value);
  });
  $$('.suggestion-chip').forEach(button => button.addEventListener('click', () => {
    $('#research-question').value = button.dataset.question;
    updateQuestionCount();
    $('#research-question').focus();
  }));
  $('#sample-btn').addEventListener('click', () => {
    const report = sampleReport();
    renderResults(report, true);
    setView('results');
  });
  $('#findings-list').addEventListener('click', event => {
    const button = event.target.closest('[data-inspect]');
    if (button) openEvidence(Number(button.dataset.inspect));
  });
  $('#close-drawer').addEventListener('click', closeEvidence);
  $('#evidence-backdrop').addEventListener('click', closeEvidence);
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeEvidence(); });
  $('#save-btn').addEventListener('click', saveCurrent);
  $('#export-btn').addEventListener('click', () => {
    if (state.currentReport && !state.isSample) window.location.href = `${API}/investigations/${encodeURIComponent(state.currentReport.id)}/export.md`;
  });
  $('#recent-list').addEventListener('click', event => {
    const button = event.target.closest('[data-open-id]');
    if (button) openInvestigation(button.dataset.openId);
  });
  $('#library-list').addEventListener('click', event => {
    const open = event.target.closest('[data-open-id]');
    const remove = event.target.closest('[data-delete-id]');
    if (open) openInvestigation(open.dataset.openId);
    if (remove) deleteInvestigation(remove.dataset.deleteId);
  });
  $('#followup-form').addEventListener('submit', event => {
    event.preventDefault();
    submitFollowup($('#followup-question').value);
  });
  $('#followup-suggestions').addEventListener('click', event => {
    const button = event.target.closest('[data-followup-suggestion]');
    if (button) {
      $('#followup-question').value = button.dataset.followupSuggestion;
      $('#followup-question').focus();
    }
  });

  updateQuestionCount();
  checkHealth();
  loadRecent();
})();
