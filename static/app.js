// State
const state = {
  tab: 'search',
  searching: false,
  searchResults: null,
  watches: [],
  chartInstance: null,
  settings: { bark_key: '', bark_server: 'https://api.day.app' },
};

// --- Utils ---
const $ = id => document.getElementById(id);
const fmt = n => n != null ? `¥${Number(n).toLocaleString('zh-CN', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}` : '—';
const fmtDate = s => s ? s.split('T')[0] : '—';
const tripLabel = t => t === 'roundtrip' ? '往返' : '单程';
const cabinLabel = c => ({ ECONOMY: '经济舱', PREMIUM_ECONOMY: '超级经济舱', BUSINESS: '商务舱', FIRST: '头等舱' }[c] || c);

function showBanner(msg, type = 'info', container = 'search-banner') {
  const el = $(container);
  if (!el) return;
  el.innerHTML = `<div class="alert-banner ${type}">${msg}</div>`;
  setTimeout(() => { if (el) el.innerHTML = ''; }, 5000);
}

// --- Tab navigation ---
function switchTab(tab) {
  state.tab = tab;
  document.querySelectorAll('nav button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.tab-content').forEach(s => s.style.display = s.id === `tab-${tab}` ? 'block' : 'none');
  if (tab === 'watches') loadWatches();
  if (tab === 'settings') loadSettings();
}

// --- Search ---
async function doSearch() {
  const origin = $('origin').value.trim();
  const destination = $('destination').value.trim();
  const depDate = $('dep-date').value;
  const retDate = $('ret-date').value;
  const tripType = $('trip-type').value;
  const cabin = $('cabin').value;
  const adults = parseInt($('adults').value) || 1;

  if (!origin || !destination || !depDate) {
    showBanner('请填写出发地、目的地和出发日期', 'warning');
    return;
  }
  if (tripType === 'roundtrip' && !retDate) {
    showBanner('往返航班请填写返程日期', 'warning');
    return;
  }

  state.searching = true;
  $('search-btn').disabled = true;
  $('search-btn').textContent = '查询中...';
  $('search-results').innerHTML = '<div class="loading">正在查询航班价格，请稍候...</div>';

  try {
    const resp = await fetch('/api/flights/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ origin, destination, departure_date: depDate, return_date: retDate || null, trip_type: tripType, cabin_class: cabin, adults }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || '查询失败');
    state.searchResults = { ...data, origin, destination, depDate, retDate, tripType, cabin, adults };
    renderSearchResults(data);
  } catch (e) {
    $('search-results').innerHTML = '';
    showBanner(`查询失败：${e.message}`, 'error');
  } finally {
    state.searching = false;
    $('search-btn').disabled = false;
    $('search-btn').textContent = '搜索航班';
  }
}

function renderSearchResults(data) {
  const container = $('search-results');
  if (!data.offers || data.offers.length === 0) {
    container.innerHTML = '<div class="empty">未找到符合条件的航班</div>';
    return;
  }

  const items = data.offers.map((o, i) => `
    <div class="offer-card ${i === 0 ? 'cheapest' : ''}">
      <div class="offer-details">
        <div class="offer-route">${data.origin} → ${data.destination}
          ${i === 0 ? '<span class="tag">最低价</span>' : ''}
        </div>
        <div class="offer-meta">
          ${o.airline} ${o.flight_number} &nbsp;·&nbsp;
          ${o.stops === 0 ? '直飞' : o.stops + '次中转'} &nbsp;·&nbsp;
          ${o.duration || ''} &nbsp;·&nbsp;
          出发 ${o.departure_time ? o.departure_time.substring(11, 16) : '—'} 到达 ${o.arrival_time ? o.arrival_time.substring(11, 16) : '—'}
        </div>
      </div>
      <div style="text-align:right">
        <div class="offer-price">${fmt(o.price_cny)}<small>/人</small></div>
        <button class="btn btn-sm btn-outline" style="margin-top:6px" onclick="openAddWatch(${i})">+ 添加监控</button>
      </div>
    </div>
  `).join('');

  container.innerHTML = `<div class="results-list">${items}</div>`;
}

function toggleReturnDate() {
  const tripType = $('trip-type').value;
  const retGroup = $('ret-date-group');
  retGroup.style.display = tripType === 'roundtrip' ? 'flex' : 'none';
}

// --- Add Watch Modal ---
function openAddWatch(offerIdx) {
  const sr = state.searchResults;
  if (!sr) return;
  const offer = sr.offers[offerIdx] || sr.offers[0];

  $('aw-origin').value = sr.origin;
  $('aw-destination').value = sr.destination;
  $('aw-dep-date').value = sr.depDate;
  $('aw-ret-date').value = sr.retDate || '';
  $('aw-trip-type').value = sr.tripType;
  $('aw-cabin').value = sr.cabin;
  $('aw-adults').value = sr.adults;
  $('aw-alert-price').value = offer ? Math.floor(offer.price_cny * 0.9) : '';
  $('aw-bark-key').value = state.settings.bark_key || '';

  $('add-watch-modal').style.display = 'flex';
}

function closeAddWatch() {
  $('add-watch-modal').style.display = 'none';
}

async function submitAddWatch() {
  const payload = {
    origin: $('aw-origin').value,
    destination: $('aw-destination').value,
    departure_date: $('aw-dep-date').value,
    return_date: $('aw-ret-date').value || null,
    trip_type: $('aw-trip-type').value,
    cabin_class: $('aw-cabin').value,
    adults: parseInt($('aw-adults').value) || 1,
    alert_price_cny: parseFloat($('aw-alert-price').value) || null,
    bark_key: $('aw-bark-key').value || null,
  };

  try {
    const resp = await fetch('/api/watches', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || '创建失败');
    closeAddWatch();
    showBanner('价格监控已添加成功', 'success', 'search-banner');
    // Save bark key to local settings
    if (payload.bark_key) {
      state.settings.bark_key = payload.bark_key;
      saveSettings();
    }
  } catch (e) {
    alert(`添加失败：${e.message}`);
  }
}

// --- Watches tab ---
async function loadWatches() {
  $('watches-list').innerHTML = '<div class="loading">加载中...</div>';
  try {
    const resp = await fetch('/api/watches');
    state.watches = await resp.json();
    renderWatches();
  } catch (e) {
    $('watches-list').innerHTML = '<div class="empty">加载失败</div>';
  }
}

function renderWatches() {
  const container = $('watches-list');
  if (!state.watches.length) {
    container.innerHTML = '<div class="empty">暂无价格监控，去搜索航班添加吧</div>';
    return;
  }

  container.innerHTML = state.watches.map(w => {
    const latest = w.latest_price_cny;
    const alert = w.alert_price_cny;
    let badgeClass = 'none', badgeText = '暂无数据';
    if (latest != null) {
      if (alert && latest <= alert) { badgeClass = 'alert'; badgeText = `${fmt(latest)} 已达目标价！`; }
      else { badgeClass = 'ok'; badgeText = fmt(latest); }
    }

    const retInfo = w.trip_type === 'roundtrip' && w.return_date ? ` ~ ${w.return_date}` : '';

    return `
    <div class="watch-card ${w.is_active ? '' : 'inactive'}" id="watch-${w.id}">
      <div class="watch-header">
        <div>
          <span class="watch-route">${w.origin} → ${w.destination}</span>
          <span class="tag">${tripLabel(w.trip_type)}</span>
          <span class="tag">${cabinLabel(w.cabin_class)}</span>
          ${!w.is_active ? '<span class="tag" style="background:#fed7d7;color:#c53030">已暂停</span>' : ''}
        </div>
        <div class="watch-actions">
          <button class="btn btn-sm btn-outline" onclick="toggleWatch(${w.id}, ${!w.is_active})">${w.is_active ? '暂停' : '启用'}</button>
          <button class="btn btn-sm btn-outline" onclick="checkNow(${w.id})">立即检查</button>
          <button class="btn btn-sm btn-outline" onclick="showChart(${w.id})">价格趋势</button>
          <button class="btn btn-sm btn-danger" onclick="deleteWatch(${w.id})">删除</button>
        </div>
      </div>
      <div class="watch-info">
        <div class="watch-info-item"><label>出发日期</label><span>${w.departure_date}${retInfo}</span></div>
        <div class="watch-info-item"><label>当前最低价</label><span><span class="price-badge ${badgeClass}">${badgeText}</span></span></div>
        <div class="watch-info-item"><label>目标价</label><span>${alert ? fmt(alert) : '未设置'}</span></div>
        <div class="watch-info-item"><label>Bark 推送</label><span>${w.bark_key ? '已配置 ✓' : '未配置'}</span></div>
        <div class="watch-info-item"><label>最后检查</label><span>${w.last_checked_at ? fmtDate(w.last_checked_at) + ' ' + w.last_checked_at.substring(11,16) : '从未'}</span></div>
        <div class="watch-info-item"><label>成人人数</label><span>${w.adults}人</span></div>
      </div>
      <div style="margin-top:10px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <label style="font-size:.8rem;color:#718096">目标价(CNY):</label>
        <input type="number" id="alert-${w.id}" value="${alert || ''}" placeholder="输入目标价格" style="width:140px;padding:5px 8px;font-size:.85rem">
        <button class="btn btn-sm btn-primary" onclick="updateAlertPrice(${w.id})">更新</button>
        <label style="font-size:.8rem;color:#718096;margin-left:8px">Bark Key:</label>
        <input type="text" id="bark-${w.id}" value="${w.bark_key || ''}" placeholder="Bark 设备 Key" style="width:200px;padding:5px 8px;font-size:.85rem">
        <button class="btn btn-sm btn-primary" onclick="updateBarkKey(${w.id})">更新</button>
      </div>
    </div>`;
  }).join('');
}

async function toggleWatch(id, active) {
  await fetch(`/api/watches/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ is_active: active }) });
  loadWatches();
}

async function deleteWatch(id) {
  if (!confirm('确认删除此价格监控及其历史数据？')) return;
  await fetch(`/api/watches/${id}`, { method: 'DELETE' });
  loadWatches();
}

async function checkNow(id) {
  const btn = event.target;
  btn.disabled = true;
  btn.textContent = '检查中...';
  try {
    const resp = await fetch(`/api/watches/${id}/check`, { method: 'POST' });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || '检查失败');
    loadWatches();
  } catch (e) {
    alert(`检查失败：${e.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = '立即检查';
  }
}

async function updateAlertPrice(id) {
  const val = parseFloat($(`alert-${id}`).value);
  if (isNaN(val) || val <= 0) { alert('请输入有效价格'); return; }
  await fetch(`/api/watches/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ alert_price_cny: val }) });
  loadWatches();
}

async function updateBarkKey(id) {
  const val = $(`bark-${id}`).value.trim();
  await fetch(`/api/watches/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ bark_key: val || null }) });
  loadWatches();
}

// --- Chart ---
async function showChart(watchId) {
  const watch = state.watches.find(w => w.id === watchId);
  const modal = $('chart-modal');
  const title = $('chart-title');
  title.textContent = watch ? `${watch.origin} → ${watch.destination} (${watch.departure_date})` : `监控 #${watchId}`;
  modal.style.display = 'flex';

  try {
    const resp = await fetch(`/api/prices/${watchId}/history?days=30`);
    const data = await resp.json();

    if (state.chartInstance) { state.chartInstance.destroy(); state.chartInstance = null; }

    const canvas = $('price-chart');
    const ctx = canvas.getContext('2d');

    if (!data.records || data.records.length === 0) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.font = '16px sans-serif';
      ctx.fillStyle = '#a0aec0';
      ctx.textAlign = 'center';
      ctx.fillText('暂无历史价格数据', canvas.width / 2, canvas.height / 2);
      return;
    }

    const labels = data.records.map(r => r.recorded_at.substring(0, 16).replace('T', ' '));
    const prices = data.records.map(r => r.price_cny);
    const alertLine = watch && watch.alert_price_cny
      ? Array(prices.length).fill(watch.alert_price_cny)
      : null;

    const datasets = [{
      label: '最低价 (CNY)',
      data: prices,
      borderColor: '#1a56db',
      backgroundColor: 'rgba(26,86,219,.08)',
      fill: true,
      tension: 0.3,
      pointRadius: 4,
    }];

    if (alertLine) {
      datasets.push({
        label: `目标价 ¥${watch.alert_price_cny}`,
        data: alertLine,
        borderColor: '#e53e3e',
        borderDash: [6, 4],
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
      });
    }

    state.chartInstance = new Chart(ctx, {
      type: 'line',
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'top' },
          tooltip: {
            callbacks: {
              label: ctx => ` ¥${ctx.parsed.y.toLocaleString()}`,
            },
          },
        },
        scales: {
          y: {
            ticks: { callback: v => `¥${v.toLocaleString()}` },
          },
        },
      },
    });
  } catch (e) {
    alert(`加载图表失败：${e.message}`);
  }
}

function closeChart() {
  $('chart-modal').style.display = 'none';
  if (state.chartInstance) { state.chartInstance.destroy(); state.chartInstance = null; }
}

// --- Settings ---
function loadSettings() {
  const saved = localStorage.getItem('cheapflight_settings');
  if (saved) {
    try { Object.assign(state.settings, JSON.parse(saved)); } catch (_) {}
  }
  $('s-bark-key').value = state.settings.bark_key || '';
  $('s-bark-server').value = state.settings.bark_server || 'https://api.day.app';
}

function saveSettings() {
  state.settings.bark_key = $('s-bark-key').value.trim();
  state.settings.bark_server = $('s-bark-server').value.trim() || 'https://api.day.app';
  localStorage.setItem('cheapflight_settings', JSON.stringify(state.settings));
  showBanner('设置已保存', 'success', 'settings-banner');
}

async function testBark() {
  const key = $('s-bark-key').value.trim();
  if (!key) { showBanner('请先填写 Bark Key', 'warning', 'settings-banner'); return; }
  const server = ($('s-bark-server').value.trim() || 'https://api.day.app').replace(/\/$/, '');
  const url = `${server}/${key}/${encodeURIComponent('CheapFlight 测试')}/` +
    encodeURIComponent('推送通知测试成功 ✓');
  try {
    const resp = await fetch(url);
    if (resp.ok) showBanner('测试推送已发送，请检查手机通知', 'success', 'settings-banner');
    else showBanner(`推送失败，HTTP ${resp.status}`, 'error', 'settings-banner');
  } catch (e) {
    showBanner(`推送失败（可能跨域）：${e.message}。请在手机收到通知后确认`, 'info', 'settings-banner');
  }
}

// --- Init ---
document.addEventListener('DOMContentLoaded', () => {
  loadSettings();

  // Set default date to tomorrow
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  $('dep-date').value = tomorrow.toISOString().split('T')[0];

  // Default return date 7 days later
  const retDefault = new Date();
  retDefault.setDate(retDefault.getDate() + 8);
  $('ret-date').value = retDefault.toISOString().split('T')[0];

  switchTab('search');
});
