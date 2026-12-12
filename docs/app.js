import { inventoryEndpoint } from './config.js';

const $ = id => document.getElementById(id);
const inventory = $('inventory');
const form = $('loot-form');
const search = $('item-search');
const matches = $('matches');
const moreMatches = $('more-matches');
const catalogPageSize = 48;
const dialog = $('use-dialog');
const confirm = $('confirm-use');
const shown = new Set();
const collator = new Intl.Collator('en', { sensitivity: 'base', numeric: true });
const aliases = {
  'kit of cartography': 'Cartographer’s Tools',
  'pint of oil': 'Oil',
  'pints of oil': 'Oil',
  'potion': 'Potion of Healing',
  'potion (normal)': 'Potion of Healing',
  'potion (greater)': 'Potion of Healing (Greater)',
  'potion (superior)': 'Potion of Healing (Superior)',
  'potion (supreme)': 'Potion of Healing (Supreme)',
  'rubies': 'Ruby'
};
const searchAliases = new Map();
for (const [name, catalogName] of Object.entries(aliases)) {
  const canonical = key(catalogName);
  const previous = searchAliases.get(canonical) || [];
  searchAliases.set(canonical, [...previous, searchText(name)]);
}
const establishedDescriptions = {
  'potion of comprehension': 'After drinking this potion, you gain the effect of Comprehend Languages for 1 hour. You understand the literal meaning of spoken languages and can read writing you touch.',
  'potion of invulnerability': 'Drinking this potion gives you Resistance to all damage for 1 minute.',
  'wand of magic detection': 'Spend 1 of the wand’s 3 charges to cast Detect Magic. The wand regains 1d3 expended charges daily at dawn.',
  'lantern of revealing': 'Burns for 6 hours on 1 pint of oil. Invisible creatures and objects are visible while in its 30-foot radius of Bright Light.',
  'diamond': 'A precious gemstone that can be traded or used as a spell component when a spell calls for a diamond of sufficient value.',
  'rubies': 'Red gemstones that can be traded or used as spell components when a spell calls for a ruby of sufficient value.',
  'bag of jewels': 'A bag of assorted jewels kept as trade treasure.',
  'gems (300 gp total)': 'A group of assorted gemstones with a recorded total value of 300 GP before any are used.',
  'gems (90 gp each)': 'Assorted gemstones valued at 90 GP each.'
};
const fallbackCategories = {
  'lantern of revealing': 'Magic items',
  'oil': 'Adventuring gear',
  'potion of healing (superior)': 'Potions'
};
const formCategories = ['Adventuring gear', 'Armor', 'Gems & valuables', 'Magic items', 'Potions', 'Reagents', 'Tools', 'Weapons'];

let items = [];
let catalogByName = new Map();
let catalogPromise;
let catalogMatches = [];
let catalogSearchVersion = 0;
let selection;
let pendingItem;
let manualMode = false;
let online = false;
let hasInventory = false;
let writing = false;
let timer;
let readController;
let failedReads = 0;

function node(tag, className, value) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (value !== undefined) element.textContent = value;
  return element;
}

function key(value) {
  return value.normalize('NFKC').toLowerCase().replace(/[‘’]/g, "'").replace(/\s+/g, ' ').trim();
}

function catalogKey(name) {
  const normalized = key(name);
  return Object.hasOwn(aliases, normalized) ? key(aliases[normalized]) : normalized;
}

function existingCatalogItem(name, category) {
  const target = catalogKey(name);
  return items.find(item => catalogKey(item.name) === target &&
    (!category || !item.category || key(item.category) === key(category)));
}

function searchText(value) {
  return key(value).replace(/[^a-z0-9+]+/g, ' ').trim();
}

function itemId(item) {
  return JSON.stringify([item.row, item.category, item.name]);
}

function describe(item, fallback = 'No description recorded.') {
  const name = key(item.name);
  const catalogName = catalogKey(item.name);
  const entry = catalogByName.get(catalogName);
  const facts = Object.hasOwn(establishedDescriptions, name) ? establishedDescriptions[name] : entry?.description || '';
  const note = item.description;
  if (!facts) return note || fallback;
  if (!note || key(note) === 'potion type not specified' || key(note) === key(facts)) return facts;
  return `${note}\n\n2024 rules · ${facts}`;
}

function groupName(item) {
  return item.category || fallbackCategories[catalogKey(item.name)] || 'Uncategorized';
}

function lookupLink(value) {
  const url = new URL('https://www.dndbeyond.com/magic-items?filter-source=146');
  if (value.trim()) url.searchParams.set('filter-search', value.trim());
  return url.href;
}

function announce(id, value, error = false) {
  const message = $(id);
  message.hidden = !value;
  message.textContent = value;
  message.dataset.error = String(error);
}

function connection(state, message) {
  const indicator = $('connection');
  indicator.dataset.state = state;
  if (indicator.textContent !== message) indicator.textContent = message;
  online = state === 'online';
  $('loot-fields').disabled = !online || writing;
  $('refresh').hidden = state !== 'offline' || !inventoryEndpoint;
}

function render() {
  inventory.setAttribute('aria-busy', 'false');
  const current = document.activeElement;
  const activeId = current?.closest('.item')?.dataset.itemId;
  const activeClass = current?.classList.contains('item-toggle') ? '.item-toggle' : '.item-use';
  const previousIndex = [...inventory.querySelectorAll('.item')].findIndex(card => card.dataset.itemId === activeId);
  const groups = new Map();
  const categories = $('categories');
  const list = $('category-options');
  const mainContent = document.createDocumentFragment();
  const navContent = document.createDocumentFragment();
  const categoriesSeen = new Set();
  const categoryLabels = new Map();
  const ungrouped = 'Uncategorized';
  for (const item of items) {
    const label = groupName(item);
    const groupKey = key(label);
    if (!groups.has(groupKey)) {
      groups.set(groupKey, []);
      categoryLabels.set(groupKey, label);
    }
    groups.get(groupKey).push(item);
    if (label !== ungrouped) categoriesSeen.add(categoryLabels.get(groupKey));
  }
  for (const label of formCategories) {
    if (![...categoriesSeen].some(category => key(category) === key(label))) categoriesSeen.add(label);
  }
  list.replaceChildren(...[...categoriesSeen].sort(collator.compare).map(category => {
    const option = node('option');
    option.value = category;
    return option;
  }));
  const sortedGroups = [...groups.keys()].sort((a, b) => {
    if (a === key(ungrouped)) return 1;
    if (b === key(ungrouped)) return -1;
    return collator.compare(a, b);
  });
  let restoredFocus;
  for (const group of sortedGroups) {
    const label = categoryLabels.get(group);
    const section = node('section', 'category');
    const heading = node('h3', '', label);
    heading.id = `category-${encodeURIComponent(group)}`;
    section.setAttribute('aria-labelledby', heading.id);
    const jump = node('a', '', label);
    jump.href = `#${encodeURIComponent(heading.id)}`;
    navContent.append(jump);
    const cards = node('div', 'item-list');
    const groupItems = groups.get(group).sort((a, b) => collator.compare(a.name, b.name));
    for (const item of groupItems) {
      const card = itemCard(item);
      if (card.dataset.itemId === activeId) restoredFocus = card.querySelector(activeClass);
      cards.append(card);
    }
    section.append(heading, cards);
    mainContent.append(section);
  }
  for (const id of shown) {
    if (!items.some(item => itemId(item) === id)) shown.delete(id);
  }
  if (!items.length) mainContent.append(node('p', 'empty', 'The stash is empty. Add loot below.'));
  inventory.replaceChildren(mainContent);
  categories.replaceChildren(navContent);
  categories.hidden = groups.size < 2;
  $('inventory-count').textContent = `${items.length} ${items.length === 1 ? 'entry' : 'entries'}`;
  if (restoredFocus) restoredFocus.focus({ preventScroll: true });
  else if (previousIndex >= 0) {
    const nextButtons = inventory.querySelectorAll('.item-use');
    (nextButtons[Math.min(previousIndex, nextButtons.length - 1)] || (online ? search : $('refresh'))).focus({ preventScroll: true });
  }
}

function itemCard(item) {
  const id = itemId(item);
  const card = node('article', 'item');
  card.dataset.itemId = id;
  const header = node('div', 'item-header');
  const use = node('button', 'item-use');
  use.type = 'button';
  use.setAttribute('aria-label', `Use ${item.name}, ${item.quantity} available`);
  use.append(node('span', '', item.name), node('span', 'quantity', `×${item.quantity}`));
  use.addEventListener('click', () => requestUse(item));
  const source = catalogByName.get(catalogKey(item.name))?.source;
  const description = node('p', 'item-details', describe(item, source ? 'See the linked rules for this item.' : undefined));
  if (source) {
    const link = node('a', '', 'Open item rules ↗');
    link.href = source;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    description.append(node('br'), link);
  }
  description.id = `description-${item.row}`;
  description.hidden = !shown.has(id);
  const toggle = node('button', 'item-toggle');
  toggle.type = 'button';
  toggle.setAttribute('aria-label', `Description for ${item.name}`);
  toggle.setAttribute('aria-controls', description.id);
  toggle.setAttribute('aria-expanded', String(!description.hidden));
  const chevron = node('span', 'chevron');
  chevron.setAttribute('aria-hidden', 'true');
  toggle.append(chevron);
  toggle.addEventListener('click', () => {
    if (shown.has(id)) shown.delete(id);
    else shown.add(id);
    description.hidden = !shown.has(id);
    toggle.setAttribute('aria-expanded', String(!description.hidden));
  });
  header.append(use, toggle);
  card.append(header, description);
  return card;
}

async function callInventory(payload, signal) {
  const url = new URL(inventoryEndpoint);
  if (!payload) url.searchParams.set('t', String(Date.now()));
  const response = await fetch(url, {
    method: payload ? 'POST' : 'GET',
    headers: payload ? { 'Content-Type': 'text/plain;charset=UTF-8' } : undefined,
    body: payload ? JSON.stringify(payload) : undefined,
    credentials: 'omit',
    cache: 'no-store',
    signal
  });
  if (!response.ok) throw new Error('Could not reach the stash.');
  const result = await response.json();
  if (!result.ok) {
    const error = new Error(result.message || 'The stash rejected this change.');
    error.rejected = true;
    throw error;
  }
  if (!Array.isArray(result.items)) throw new Error('The stash returned an invalid response.');
  return result.items;
}

function acceptInventory(next) {
  const changed = !hasInventory || JSON.stringify(items) !== JSON.stringify(next);
  items = next;
  hasInventory = true;
  connection('online', 'Synced with Google Sheets');
  if (changed) render();
}

function schedule() {
  clearTimeout(timer);
  if (!document.hidden && !writing) timer = setTimeout(refresh, failedReads ? Math.min(30000, 4000 * 2 ** failedReads) : 3200);
}

async function refresh() {
  if (!inventoryEndpoint || writing || readController || document.hidden) return;
  clearTimeout(timer);
  const controller = new AbortController();
  readController = controller;
  const deadline = setTimeout(() => controller.abort('timeout'), 12000);
  try {
    const next = await callInventory(null, controller.signal);
    if (controller.signal.aborted || writing) return;
    failedReads = 0;
    acceptInventory(next);
  } catch (error) {
    if (controller.signal.reason === 'superseded') return;
    failedReads += 1;
    connection('offline', hasInventory ? 'Connection lost · showing last sync' : 'Could not connect to the stash');
    if (!hasInventory) {
      inventory.setAttribute('aria-busy', 'false');
      inventory.replaceChildren(node('p', 'empty', error.rejected ? error.message : 'Inventory is temporarily unavailable.'));
    }
  } finally {
    clearTimeout(deadline);
    readController = null;
    schedule();
  }
}

async function write(payload) {
  writing = true;
  clearTimeout(timer);
  readController?.abort('superseded');
  $('loot-fields').disabled = true;
  const controller = new AbortController();
  const deadline = setTimeout(() => controller.abort(), 22000);
  try {
    acceptInventory(await callInventory(payload, controller.signal));
  } catch (error) {
    if (error.rejected) throw error;
    throw new Error('The change could not be confirmed. Check the refreshed inventory before trying again.');
  } finally {
    clearTimeout(deadline);
    writing = false;
    $('loot-fields').disabled = !online;
    void refresh();
  }
}

function requestUse(item) {
  if (writing) return;
  if (!online) {
    announce('inventory-message', 'Reconnect to the stash before using an item.', true);
    return;
  }
  pendingItem = item;
  $('use-description').textContent = `Remove one ${item.name} from the party stash?`;
  announce('use-message', '');
  announce('inventory-message', '');
  confirm.disabled = false;
  dialog.showModal();
}

confirm.addEventListener('click', async () => {
  if (!pendingItem || writing) return;
  const { row, name, category } = pendingItem;
  confirm.disabled = true;
  $('cancel-use').disabled = true;
  announce('use-message', 'Saving…');
  try {
    await write({ action: 'use', row, name, category });
    dialog.close();
    announce('inventory-message', `Used one ${name}.`);
    const next = [...inventory.querySelectorAll('.item')].find(card => card.dataset.itemId === itemId(pendingItem));
    (next?.querySelector('.item-use') || inventory.querySelector('.item-use') || search).focus({ preventScroll: true });
  } catch (error) {
    announce('use-message', error.message, true);
  } finally {
    $('cancel-use').disabled = false;
  }
});

$('cancel-use').addEventListener('click', () => dialog.close());
dialog.addEventListener('cancel', event => { if (writing) event.preventDefault(); });

function loadCatalog() {
  if (!catalogPromise) {
    const moduleUrl = new URL(import.meta.url);
    const catalogUrl = new URL('./catalog.json', moduleUrl);
    catalogUrl.search = moduleUrl.search;
    catalogPromise = fetch(catalogUrl)
      .then(response => {
        if (!response.ok) throw new Error('Catalog unavailable');
        return response.json();
      })
      .then(entries => {
        const indexed = entries.map(([name, category, description, source]) => indexLoot({ name, category, description, source }));
        catalogByName = new Map(indexed.map(entry => [entry.canonical, entry]));
        if (hasInventory) render();
        return indexed;
      })
      .catch(error => {
        catalogPromise = undefined;
        throw error;
      });
  }
  return catalogPromise;
}

function select(entry) {
  selection = entry;
  search.value = entry.name;
  clearSearchResults();
  $('selection').hidden = false;
  $('selected-name').textContent = entry.name;
  $('selected-description').textContent = entry.description;
  $('selected-description').hidden = !entry.description;
  if (entry.source) {
    $('rules-lookup').href = entry.source;
    $('rules-lookup').textContent = 'Open item rules ↗';
  }
  $('item-category').value = entry.category;
  $('quantity').focus();
}

function indexLoot(entry) {
  const canonical = catalogKey(entry.name);
  const search = searchText(entry.name);
  const searchCategory = searchText(entry.category);
  const alternateNames = [searchText(canonical), ...(searchAliases.get(canonical) || [])];
  return { ...entry, canonical, search, searchCategory, alternateNames, searchWords: [search, searchCategory, ...alternateNames].join(' ') };
}

function availableLoot(entries) {
  const stocked = new Set(items.map(item => catalogKey(item.name)));
  const stashEntries = items.map(item => indexLoot({
    name: item.name, category: groupName(item), description: describe(item, ''), inStash: true,
    source: catalogByName.get(catalogKey(item.name))?.source
  }));
  return [...stashEntries, ...entries.filter(entry => !stocked.has(entry.canonical))];
}

async function searchCatalog(browse = false) {
  selection = null;
  $('selection').hidden = true;
  $('rules-lookup').href = lookupLink(search.value);
  $('rules-lookup').textContent = 'Browse D&D Beyond ↗';
  clearSearchResults();
  const query = searchText(search.value);
  if ((!browse && query.length < 2) || manualMode) return;
  const searchVersion = catalogSearchVersion;
  const entries = await loadCatalog().catch(() => null);
  if (searchVersion !== catalogSearchVersion) return;
  try {
    const terms = query ? query.split(' ').map(term => term.length > 3 ? term.replace(/([^sui])s$/, '$1') : term) : [];
    catalogMatches = availableLoot(entries || []).filter(item => terms.every(term => item.searchWords.includes(term)))
      .sort((a, b) => rank(a, query) - rank(b, query) || collator.compare(a.name, b.name));
    if (catalogMatches.length) showSearchResults();
    else announce('search-message', entries ? 'No matching item. Search D&D Beyond or enter the item manually.' :
      'No stash match. The D&D catalog is temporarily unavailable.', !entries);
  } catch (_) {
    announce('search-message', 'Item search is temporarily unavailable. Enter the item manually.', true);
  }
}

function clearSearchResults() {
  catalogSearchVersion += 1;
  catalogMatches = [];
  matches.hidden = true;
  matches.replaceChildren();
  moreMatches.hidden = true;
  announce('search-message', '');
}

function showSearchResults(focusNew = false) {
  const start = matches.children.length;
  const nextPage = catalogMatches.slice(start, start + catalogPageSize).map(entry => {
    const li = node('li');
    const button = node('button', '', entry.name);
    button.type = 'button';
    const detail = entry.inStash ? ' · In stash' : entry.description ? '' : ' · Rulebook reference';
    button.append(node('small', '', entry.category + detail));
    button.addEventListener('click', () => select(entry));
    li.append(button);
    return li;
  });
  matches.append(...nextPage);
  matches.hidden = false;
  const shownCount = matches.children.length;
  const total = catalogMatches.length;
  moreMatches.hidden = shownCount === total;
  announce('search-message', shownCount < total ? `Showing ${shownCount} of ${total} matches` : `${total} ${total === 1 ? 'match' : 'matches'}`);
  if (focusNew) nextPage[0]?.firstElementChild.focus();
}

function rank(item, query) {
  if (item.search === query) return 0;
  if (item.alternateNames.includes(query) || item.searchCategory === query) return 1;
  if (item.search.startsWith(`${query} `)) return 2;
  if (item.search.startsWith(query)) return 3;
  return 4;
}

function setManual(enabled) {
  manualMode = enabled;
  search.disabled = enabled;
  $('manual').setAttribute('aria-expanded', String(enabled));
  $('manual').textContent = enabled ? 'Back to rules search' : 'Enter an item manually';
  $('manual-fields').hidden = !enabled;
  $('custom-name').required = enabled;
  $('custom-description').required = enabled;
  $('rules-lookup').href = lookupLink(enabled ? $('custom-name').value : search.value);
  $('rules-lookup').textContent = 'Browse D&D Beyond ↗';
  if (enabled) {
    $('custom-name').value = selection?.name || search.value;
    $('rules-lookup').href = lookupLink($('custom-name').value);
    selection = null;
    $('selection').hidden = true;
    clearSearchResults();
    if (!$('item-category').value) $('item-category').value = 'Adventuring gear';
  }
}

search.addEventListener('input', () => void searchCatalog());
$('browse-loot').addEventListener('click', () => {
  if (manualMode) setManual(false);
  search.value = '';
  void searchCatalog(true);
  search.focus();
});
moreMatches.addEventListener('click', () => showSearchResults(true));
$('custom-name').addEventListener('input', () => {
  $('rules-lookup').href = lookupLink($('custom-name').value);
  $('rules-lookup').textContent = 'Browse D&D Beyond ↗';
});
search.addEventListener('keydown', event => {
  if (event.key === 'ArrowDown' || event.key === 'Enter') {
    const firstMatch = matches.hidden ? null : matches.querySelector('button');
    if (firstMatch) {
      event.preventDefault();
      if (event.key === 'Enter') firstMatch.click();
      else firstMatch.focus();
    }
  }
});
$('manual').addEventListener('click', () => {
  setManual(!manualMode);
  if (manualMode) $('custom-name').focus();
  else {
    search.focus();
    void searchCatalog();
  }
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (writing || !online) return;
  if (!manualMode && !selection) {
    announce('loot-message', 'Choose a search result or enter the item manually.', true);
    search.focus();
    return;
  }
  const name = manualMode ? $('custom-name').value.trim() : selection.name;
  const description = manualMode ? $('custom-description').value.trim() : selection.description.slice(0, 700);
  const category = $('item-category').value.trim();
  if (!name || !category || (manualMode && !description)) {
    announce('loot-message', 'Enter an item name, description, and category.', true);
    return;
  }
  const quantity = Number($('quantity').value);
  const otherName = manualMode ? '' : existingCatalogItem(name, category)?.name || '';
  announce('loot-message', 'Saving…');
  try {
    await write({ action: 'add', name, category, quantity, description, existingName: otherName });
    form.reset();
    setManual(false);
    selection = null;
    $('selection').hidden = true;
    clearSearchResults();
    announce('loot-message', `Added ${quantity} × ${name}.`);
  } catch (error) {
    announce('loot-message', error.message, true);
  }
});

$('refresh').addEventListener('click', () => void refresh());
window.addEventListener('online', () => void refresh());
document.addEventListener('visibilitychange', () => {
  if (document.hidden) clearTimeout(timer);
  else void refresh();
});

if (inventoryEndpoint) {
  void refresh();
  void loadCatalog().catch(() => {});
} else {
  connection('offline', 'Waiting for the Google Sheets connection');
  inventory.setAttribute('aria-busy', 'false');
  inventory.replaceChildren(node('p', 'empty', 'The shared stash will appear once Google Sheets is connected.'));
}
