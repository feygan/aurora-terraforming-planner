import { createTerraformingView } from './forecast/forecast.js';

const element = id => document.getElementById(id);
const home = element('home');
const workspace = element('workspace');
const forecastRoot = element('forecast');
const sourceDialog = element('source-dialog');
const gameSelect = element('game-select');
const raceSelect = element('race-select');
const status = element('shell-status');
const api = window.planner;
const forecast = createTerraformingView({ request: (operation, args) => api.request(operation, args) });
const sourceButtons = ['open-primary', 'open-demo', 'refresh-save', 'change-save'].map(element);
let active;
let candidate;
let revision = 0;
let busy = false;
let statusTimer;

function notify(message = '', error = false, persistent = false) {
  clearTimeout(statusTimer);
  status.textContent = message;
  status.dataset.error = String(error);
  if (message && !error && !persistent) {
    statusTimer = setTimeout(() => { status.textContent = ''; }, 5000);
  }
}

function lock(value) {
  busy = value;
  sourceButtons.forEach(button => { button.disabled = value; });
  gameSelect.disabled = raceSelect.disabled = value;
  element('source-cancel').disabled = value;
  element('source-submit').disabled = value || !raceSelect.selectedOptions.length;
  forecastRoot.inert = value;
  workspace.setAttribute('aria-busy', String(value));
}

function reason(error) {
  return error?.message || (typeof error === 'string' ? error : 'The planner could not complete this operation.');
}

function fileName(path) {
  return path.split(/[\\/]/).pop() || path;
}

function selectOptions(control, records, id, selected) {
  const options = records.map(row => new Option(row.name || String(row[id]), String(row[id])));
  control.replaceChildren(...options);
  if (selected != null && records.some(row => row[id] === selected)) control.value = String(selected);
}

function fillCivilisations(preferredRace) {
  const game = candidate.campaigns.find(row => String(row.gameId) === gameSelect.value);
  const races = game?.civilisations ?? [];
  selectOptions(raceSelect, races, 'raceId', preferredRace);
  element('source-feedback').textContent = races.length ? '' : 'This campaign has no selectable civilisation.';
  element('source-submit').disabled = !races.length;
}

function offerCampaign(path, campaigns) {
  if (!campaigns.length) throw new Error('No Aurora campaigns were found in this save.');
  candidate = { path, campaigns };
  const previous = active?.path === path ? active : null;
  const firstPlayable = campaigns.find(game => game.civilisations?.length);
  selectOptions(gameSelect, campaigns, 'gameId', previous?.gameId ?? firstPlayable?.gameId);
  fillCivilisations(previous?.raceId);
  element('source-filename').textContent = path;
  sourceDialog.showModal();
  gameSelect.focus();
}

async function chooseSave() {
  if (busy) return;
  lock(true);
  notify();
  try {
    const path = await api.pickSave();
    if (!path) return;
    notify('Reading campaigns…', false, true);
    const { campaigns } = await api.request('campaigns', { path });
    offerCampaign(path, campaigns);
    notify();
  } catch (error) {
    notify(reason(error), true);
  } finally {
    lock(false);
    if (sourceDialog.open) gameSelect.focus();
  }
}

async function present(source, info, { refresh = false } = {}) {
  active = { ...source, info };
  revision += 1;
  const isExample = source.kind === 'demo';
  const name = info.gameName || source.gameName || (isExample ? 'Lumen' : 'Aurora campaign');
  const race = info.raceName || source.raceName;
  const date = info.gameDate != null ? String(info.gameDate) : '';
  element('source-type').textContent = isExample ? 'Example campaign' : 'Aurora save';
  element('session-title').textContent = name;
  element('session-details').textContent = [race, date && ('Game date ' + date), source.path && fileName(source.path)].filter(Boolean).join('  ·  ');
  element('change-save').textContent = isExample ? 'Open Aurora save' : 'Change save';
  element('refresh-save').hidden = isExample;
  home.hidden = true;
  workspace.hidden = false;
  const start = !refresh && info.bodyId != null
    ? { bodyId: info.bodyId, systemId: info.systemId, starId: info.starId } : undefined;
  await forecast.mount(forecastRoot, {
    revision,
    campaignKey: isExample ? 'demo' : JSON.stringify([source.path, source.gameId, source.raceId]),
    start,
    autoCalculate: isExample && Boolean(start),
  });
  if (!refresh) element('session-title').focus({ preventScroll: true });
}

async function openDemo() {
  if (busy) return;
  lock(true);
  notify('Loading the example campaign…', false, true);
  try {
    const info = await api.request('demo', {});
    await present({ kind: 'demo' }, info);
    notify();
  } catch (error) {
    notify(reason(error), true);
  } finally {
    lock(false);
  }
}

async function loadSource(event) {
  event.preventDefault();
  if (!candidate || busy) return;
  const game = candidate.campaigns.find(row => String(row.gameId) === gameSelect.value);
  const race = game?.civilisations.find(row => String(row.raceId) === raceSelect.value);
  if (!race) return;
  const source = { kind: 'save', path: candidate.path, gameId: game.gameId, raceId: race.raceId,
    gameName: game.name, raceName: race.name };
  lock(true);
  element('source-feedback').textContent = 'Loading the selected campaign…';
  try {
    const info = await api.request('sync', { path: source.path, gameId: source.gameId, raceId: source.raceId });
    sourceDialog.close();
    await present(source, info);
    notify(info.warnings?.join(' ') || '');
  } catch (error) {
    if (sourceDialog.open) element('source-feedback').textContent = reason(error);
    else notify(reason(error), true);
  } finally {
    lock(false);
  }
}

async function refreshSave() {
  if (busy || active?.kind !== 'save') return;
  const { path, gameId, raceId } = active;
  lock(true);
  notify('Refreshing from your save…', false, true);
  try {
    const info = await api.request('sync', { path, gameId, raceId });
    await present(active, info, { refresh: true });
    notify(info.warnings?.join(' ') || 'Forecast inputs refreshed from your save.');
  } catch (error) {
    notify(reason(error), true);
  } finally {
    lock(false);
  }
}

element('open-primary').addEventListener('click', chooseSave);
element('change-save').addEventListener('click', chooseSave);
element('open-demo').addEventListener('click', openDemo);
element('refresh-save').addEventListener('click', refreshSave);
element('source-form').addEventListener('submit', loadSource);
element('source-cancel').addEventListener('click', () => sourceDialog.close());
sourceDialog.addEventListener('close', () => { candidate = undefined; });
sourceDialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
gameSelect.addEventListener('change', () => fillCivilisations());
window.addEventListener('pagehide', () => forecast.unmount());

// A local sphere shaded from a continuous height field. The contour intervals
// follow the sampled surface so the illustration stays crisp as the panel resizes.
const chart = element('planet-drawing');
const context = chart.getContext('2d');
function drawContours() {
  if (home.hidden || !context) return;
  const rect = chart.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const density = Math.min(window.devicePixelRatio || 1, 1.5);
  const w = Math.round(rect.width * density);
  const h = Math.round(rect.height * density);
  if (chart.width === w && chart.height === h && chart.dataset.painted) return;
  chart.width = w;
  chart.height = h;
  chart.dataset.painted = 'true';
  const pixels = context.createImageData(w, h);
  const rgba = pixels.data;
  const radius = Math.min(w * .35, h * .365);
  const cx = w * .53;
  const cy = h * .50;
  for (let y = Math.max(0, Math.floor(cy - radius)); y < Math.min(h, Math.ceil(cy + radius)); y++) {
    const v = (cy - y) / radius;
    for (let x = Math.max(0, Math.floor(cx - radius)); x < Math.min(w, Math.ceil(cx + radius)); x++) {
      const u = (x - cx) / radius;
      const distance = u * u + v * v;
      if (distance > 1) continue;
      const z = Math.sqrt(1 - distance);
      const a = .77 * u + .64 * z, b = v, c = -.64 * u + .77 * z;
      const curve = 1.2 * Math.sin(3.2 * a + 2.4 * b + .7 * Math.cos(4 * c))
        + .68 * Math.cos(4.7 * b - 2 * c) + .35 * Math.sin(7.2 * a + 4 * c + 1.1 * Math.sin(3.2 * b))
        + .12 * Math.sin(13 * a + 8 * b);
      const step = curve * 5;
      const contour = Math.max(0, 1 - Math.abs(step - Math.round(step)) / .115);
      const depth = Math.max(0, -.42 * u + .48 * v + .63 * z);
      const land = Math.min(1, Math.max(0, (curve + .25) * 3));
      const grain = Math.sin(32 * u + 61 * v) * Math.cos(69 * u - 16 * v);
      const p = (y * w + x) * 4;
      rgba[p] = 19 + depth * 34 + land * 8 + contour * (12 + 40 * depth) + grain;
      rgba[p + 1] = 48 + depth * 58 + land * 16 + contour * (16 + 36 * depth) + grain;
      rgba[p + 2] = 51 + depth * 51 + land * 10 + contour * (13 + 32 * depth) + grain;
      rgba[p + 3] = Math.min(255, (1 - Math.sqrt(distance)) * radius * 255);
    }
  }
  context.putImageData(pixels, 0, 0);
  context.strokeStyle = 'rgba(149, 207, 187, .46)';
  context.lineWidth = density;
  context.beginPath();
  context.arc(cx, cy, radius + density * 1.5, 0, Math.PI * 2);
  context.stroke();
  context.strokeStyle = 'rgba(146, 198, 180, .24)';
  context.setLineDash([2 * density, 6 * density]);
  context.beginPath();
  context.arc(cx, cy, radius * 1.15, -.92 * Math.PI, .72 * Math.PI);
  context.stroke();
  context.setLineDash([]);
}
if (context) new ResizeObserver(drawContours).observe(chart);
