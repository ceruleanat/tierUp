// static/app.js
import { byId, goTo, say } from './page.js';
import { ROUNDS } from './progress.js';
import { closeRun, openRun } from './run.js';
import { BROKEN, drawList, firstPick, isReady } from './shelf.js';

const SHELF_WAIT = 2000;
const UNKNOWN = 'There’s no procedure at that address. Pick one here.';
const DRAFT = 'That one is still a draft. Pick another for now.';
const STACKED = window.matchMedia('(max-width: 1040px)');

let shelf = JSON.parse(byId('shelf').textContent);
let arrivals = 0;
let picked = null;

/** The list as it is now, since a procedure can be edited while the page is open; without an answer, the last one. */
async function freshShelf() {
    try {
        const response = await fetch('/shelf', { signal: AbortSignal.timeout(SHELF_WAIT) });
        return response.ok ? await response.json() : shelf;
    } catch {
        return shelf;
    }
}

/** Turns to the list or a run; a run left behind takes no more answers. */
function turnTo(page) {
    if (page !== 'run') closeRun();
    for (const each of ['shelf', 'run']) byId(`page-${each}`).hidden = each !== page;
    if (page) window.scrollTo(0, 0);
}

function drawShelf() {
    byId('cards').style.setProperty('--rows', shelf.length);
    byId('cards').replaceChildren(...drawList(shelf, picked, pick, drawShelf));
}

/** Opens a procedure in place. On a phone the one above it closes, so the page moves to keep the pressed row still. */
function pick(id) {
    const before = byId(`pick-${id}`).getBoundingClientRect().top;
    picked = id;
    window.history.replaceState(null, '', `#/${id}/results`);
    byId('shelf-notice').hidden = true;
    drawShelf();
    const row = byId(`pick-${id}`);
    row.focus({ preventScroll: true });
    window.scrollBy(0, row.getBoundingClientRect().top - before);
}

function showShelf(notice) {
    document.title = 'Tier Up';
    if (!shelf.some((sop) => sop.id === picked && isReady(sop))) picked = firstPick(shelf)?.id;
    drawShelf();
    byId('shelf-notice').textContent = notice;
    byId('shelf-notice').hidden = !notice;
    turnTo('shelf');
    if (notice) say(notice);
}

/** Where a run starts from its address: guided, whole, or a round and its rough edge. */
function startAt(sop, mode, edge) {
    if (edge == null) return ['guided', 'whole'].includes(mode) ? mode : null;
    return Object.hasOwn(ROUNDS, mode) && sop.edges.some(({ id }) => id === edge) ? `${mode}:${edge}` : null;
}

/** Addresses are #/procedure/results (picked in the list), /guided, /whole, /spot/edge and /fix/edge, so Back and a refresh work. */
async function route(arriving) {
    arrivals += 1;
    const arrival = arrivals;
    const [, id, mode, edge] = window.location.hash.split('/');
    if (!arriving && (!id || mode === 'results')) {
        turnTo(null);
        shelf = await freshShelf();
        if (arrival !== arrivals) return;
    }
    const sop = shelf.find((each) => each.id === id);
    const ready = sop && isReady(sop);
    const start = ready && startAt(sop, mode, edge);
    if (start) {
        picked = id;
        turnTo('run');
        openRun(sop, start);
    } else if (ready && mode === 'results' && edge == null) {
        picked = id;
        showShelf('');
        if (arriving) return;
        byId(`pick-${id}`).focus({ preventScroll: true });
        if (STACKED.matches) byId(`pick-${id}`).scrollIntoView();
    } else {
        showShelf(!id ? '' : sop?.broken ? BROKEN : sop?.questions ? DRAFT : UNKNOWN);
        if (!arriving) byId('shelf-title').focus();
    }
}

window.addEventListener('hashchange', () => route(false));
byId('leave').addEventListener('click', () => goTo(window.location.hash.split('/')[1], 'results'));
route(true);
