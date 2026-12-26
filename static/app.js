// static/app.js
import { byId, goTo, say } from './page.js';
import { ROUNDS } from './progress.js';
import { drawResults } from './results.js';
import { closeRun, openRun } from './run.js';
import { BROKEN, drawCard } from './shelf.js';

const SHELF_WAIT = 2000;
const UNKNOWN = 'There’s no procedure at that address. Pick one here.';
const DRAFT = 'That one is still a draft. Pick another for now.';

let shelf = JSON.parse(byId('shelf').textContent);
let arrivals = 0;

/** The list as it is now, since a procedure can be edited while the page is open; without an answer, the last one. */
async function freshShelf() {
    try {
        const response = await fetch('/shelf', { signal: AbortSignal.timeout(SHELF_WAIT) });
        return response.ok ? await response.json() : shelf;
    } catch {
        return shelf;
    }
}

/** Turns to one of the three pages; a run left behind takes no more answers. */
function turnTo(page) {
    if (page !== 'run') closeRun();
    for (const each of ['shelf', 'results', 'run']) byId(`page-${each}`).hidden = each !== page;
    if (page) window.scrollTo(0, 0);
}

function showShelf(notice) {
    document.title = 'Tier Up';
    byId('cards').replaceChildren(...shelf.map(drawCard));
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

/** Addresses are #/procedure/results, /guided, /whole, /spot/edge and /fix/edge, so a refresh and Back find their place. */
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
    const ready = sop && !sop.broken && !sop.questions;
    const start = ready && startAt(sop, mode, edge);
    if (start) {
        turnTo('run');
        openRun(sop, start);
    } else if (ready && mode === 'results' && edge == null) {
        drawResults(sop);
        turnTo('results');
        if (!arriving) byId('results-title').focus();
    } else {
        showShelf(!id ? '' : sop?.broken ? BROKEN : sop?.questions ? DRAFT : UNKNOWN);
        if (!arriving) byId('shelf-title').focus();
    }
}

window.addEventListener('hashchange', () => route(false));
byId('leave').addEventListener('click', () => goTo(window.location.hash.split('/')[1], 'results'));
byId('to-shelf').addEventListener('click', () => goTo());
route(true);
