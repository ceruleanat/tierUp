// static/run.js
import { drawHand, moveArrivals, standing } from './bench.js';
import { costOf, drawEnd, headOf } from './challenge.js';
import { burst, clear, drawCoach, drawPages, drawPath,follow, isAway, letGo, settle, spoken } from './coach.js';
import { drawLesson } from './lesson.js';
import { byId, DIALOG, el, FIELDS, goTo, POPUP, say, walk } from './page.js';
import { dropRun, keepTaught, progress, record, savedRun, saveRun } from './progress.js';

export const CHANGED = 'This job changed since your last run. Start from step 1.';
const NO_ANSWER = 'That didn’t go through. Press the button again.';
const NOT_LOADED = 'Tier Up’s server isn’t answering.';
const ANSWER_WAIT = 10000;
const phone = window.matchMedia('(max-width: 900px)');

// The run on the page: its procedure, its moves, the server's last view, and what is in front.
let run = null;

async function send(mine, moves) {
    try {
        const response = await fetch(`/run/${mine.sop.id}`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ start: mine.start, moves }), signal: AbortSignal.timeout(ANSWER_WAIT),
        });
        const reply = await response.json();
        return response.ok ? { view: reply } : { error: reply.error || NO_ANSWER, refused: response.status === 422 };
    } catch {
        return { error: NO_ANSWER, lost: true };
    }
}

/** A coached run looks different from the rest, and from itself during its lesson and at its end. */
function dress(mine) {
    const { classList } = byId('page-run');
    const coached = Boolean(mine?.view?.coach);
    if (!coached || mine.learning || mine.view.done) letGo();
    classList.toggle('coached', coached);
    classList.toggle('learning', coached && mine.learning);
    classList.toggle('ended', coached && !mine.learning && mine.view.done);
    byId('lesson').hidden = !(coached && mine.learning);
}

export function closeRun() {
    run = null;
    dress(null);
    settle();
}

export async function openRun(sop, start, note = '', teach = true) {
    const mine = {
        sop, start, moves: [], view: null, note, wrong: null, tab: null, front: null, opener: null, holding: '', taken: null, html: {}, busy: true,
        learning: false, near: null,
    };
    run = mine;
    dress(null);
    document.title = `${sop.title} · Tier Up`;
    // A new address each time: a browser never asks again for a stylesheet that once failed to load.
    byId('look').href = `/look/${sop.id}.css?at=${Date.now()}`;
    byId('run-title').replaceChildren(...headOf(sop, start));
    for (const id of ['stages', 'tag', 'tabs', 'panels', 'benches']) byId(id).replaceChildren();
    drawNote();
    mark(null);
    const saved = savedRun(sop.id, start);
    const moves = saved?.moves ?? [];
    const { view, error, lost, refused } = await send(mine, moves);
    if (mine !== run) return;
    mine.busy = false;
    if (lost) {
        drawStuck(NOT_LOADED, 'Try again', () => openRun(sop, start, note));
    } else if (saved && (refused || (view && view.sop.version !== saved.version))) {
        restartChanged(mine, true);
    } else if (!view) {
        drawStuck(error, 'Back to the list', () => goTo());
    } else {
        mine.moves = moves;
        accept(mine, view, null);
        const starting = teach && !saved;
        if (view.lesson && !view.done && (starting || !progress(sop.id).taught)) openLesson();
    }
}

/** Starts an edited job again: with its lesson when it was just opened, straight at the work when it was being played. */
function restartChanged(mine, teach = false) {
    dropRun(mine.sop.id, mine.start);
    openRun(mine.sop, mine.start, CHANGED, teach);
}

function startOver() {
    dropRun(run.sop.id, run.start);
    openRun(run.sop, run.start, '', false);
}

function keepRun({ sop, start, moves, view }) {
    saveRun(sop.id, start, { version: view.sop.version, moves, step: view.step?.number ?? null, done: view.done });
}

/** Shows the lesson from this card on, before a job's first press or in the middle of it, and then the work again. */
function openLesson(at = 0) {
    const mine = run;
    const turn = (learning) => {
        if (mine !== run) return;
        mine.learning = learning;
        dress(mine);
        drawStages(mine.view);
        window.scrollTo(0, 0);
        byId(learning ? 'lesson-title' : 'tag-title').focus({ preventScroll: true });
        mark(mine.view.hint);
        settle(mine.near);
        if (learning) return;
        keepTaught(mine.sop.id);
        keepRun(mine);
        clear();
        say(spoken(mine.view, false));
    };
    drawLesson(mine.view.lesson, { finish: () => turn(false), back: mine.moves.length > 0 }, at);
    turn(true);
}

function accept(mine, view, move) {
    const before = mine.view;
    if (before && before.sop.version !== view.sop.version) {
        restartChanged(mine);
        return;
    }
    mine.view = view;
    if (before || mine.moves.length) keepRun(mine);
    if (move) record(mine.sop.id, before, view);
    draw(mine, before, move);
}

/** A choice that was never played goes back to what the job really holds. */
function putBack(control) {
    if (control?.tagName === 'SELECT') for (const each of control.options) each.selected = each.defaultSelected;
}

/** What the job looks like after these moves, or null when no answer came or the run is no longer this one. */
async function reach(mine, moves) {
    mine.busy = true;
    const { view, error, refused } = await send(mine, moves);
    if (mine !== run) return null;
    if (refused) {
        // The press may be at fault, or the job may have been edited under the run: its own moves tell which.
        const again = await send(mine, mine.moves);
        if (mine !== run) return null;
        if (again.refused || (again.view && again.view.sop.version !== mine.view.sop.version)) {
            restartChanged(mine);
            return null;
        }
    }
    mine.busy = false;
    if (view) return view;
    mine.note = error;
    drawNote();
    byId('note').scrollIntoView({ block: 'nearest' });
    say(error);
    return null;
}

function standBy(mine, control) {
    const box = control.getBoundingClientRect();
    mine.near = { x: box.right + window.scrollX, y: box.top + window.scrollY };
}

/** Plays one move. While one is on its way, or once the job is done, a press does nothing. */
async function play(move, control) {
    const mine = run;
    if (!mine?.view || mine.busy || mine.view.done) {
        putBack(control);
        return;
    }
    if (control && byId('work').contains(control)) standBy(mine, control);
    const moves = [...mine.moves, move];
    const view = await reach(mine, moves);
    if (!view) {
        putBack(control);
        return;
    }
    mine.moves = moves;
    mine.note = (!view.coach?.note && view.tell) || '';
    mine.wrong = view.ask?.again ? move.value : null;
    accept(mine, view, move);
}

/** Takes the job back to before it last changed, beside what was pressed then; from its start, to the lesson's last card. */
async function goBack() {
    const mine = run;
    if (mine.busy) return;
    const { back, lesson } = mine.view;
    if (back == null) {
        openLesson(lesson.length - 1);
        return;
    }
    const undone = mine.moves[back].do;
    const moves = mine.moves.slice(0, back);
    const view = await reach(mine, moves);
    if (!view) return;
    Object.assign(mine, { moves, note: '', wrong: null });
    accept(mine, view, null);
    if (mine !== run) return;
    // A popup that opens again would take the keyboard, and Back is often pressed more than once.
    byId('back').focus({ preventScroll: true });
    if (!screenWith(mine, undone)) return;
    bring(mine, screenWith(mine, undone).id);
    standBy(mine, controls(undone).find(shown));
    settle(mine.near);
    follow(undone);
}

/** Brings what was just said, and then the control a hint names, onto the screen. */
function reveal(mine) {
    if (mine.note) byId('note').scrollIntoView({ block: 'nearest' });
    if (mine.view.hint) document.querySelector('.hinted')?.scrollIntoView({ block: 'nearest' });
}

function drawNote() {
    byId('note').textContent = run.note;
    byId('note').hidden = !run.note;
}

function drawStuck(text, label, onclick) {
    byId('tag').replaceChildren(el('h2', { id: 'tag-title', tabindex: '-1' }, text),
        el('div', { class: 'actions' }, el('button', { type: 'button', class: 'main', onclick }, label)));
    byId('tag-title').focus();
}

function drawStages(view) {
    if (view.coach) {
        byId('stages').replaceChildren(...drawPath(view, run.learning));
        return;
    }
    byId('stages').replaceChildren(...view.stages.map((stage) => {
        const done = stage.steps.filter((each) => each === 'done').length;
        return el('li', { class: stage.state, 'aria-current': stage.state === 'now' ? 'step' : null }, stage.name,
            el('span', { class: 'pips', role: 'img', 'aria-label': `${done} of ${stage.steps.length} done` },
                ...stage.steps.map((each) => el('i', { class: each }))));
    }));
}

function drawAsk(mine, move) {
    const { ask } = mine.view;
    const old = byId('ask');
    const chosen = old?.dataset.ask === ask.id && move?.do !== ask.id ? old.elements.answer.value : null;
    const confirm = el('button', { id: 'confirm', class: 'main', disabled: !chosen }, 'Confirm');
    return el('form', {
        id: 'ask', class: 'ask', 'data-ask': ask.id,
        onsubmit: (event) => {
            event.preventDefault();
            const value = new FormData(event.target).get('answer');
            if (value) play({ do: ask.id, value });
        },
        onchange: () => { confirm.disabled = false; },
    }, el('fieldset', {}, el('legend', {}, ask.again || ask.prompt), ...ask.choices.map((each) => el('label', {
        class: each.id === mine.wrong ? 'choice wrong' : 'choice',
    }, el('input', { type: 'radio', name: 'answer', id: `answer-${each.id}`, value: each.id, checked: each.id === chosen }), each.text))), confirm);
}

function drawSlip(slip) {
    return el('div', { class: 'slip' }, el('p', {}, slip.tell),
        slip.fix ? el('p', {}, el('strong', {}, 'To put it right: '), slip.fix) : null);
}

/** Guided, the tag is the step in hand. In a challenge it is only the goal, or what to turn to after a slip. */
function drawTag(mine, move) {
    const { view } = mine;
    const { step, goal, slip } = view;
    if (view.done) {
        byId('tag').replaceChildren(...drawEnd(mine.sop, view, Boolean(move), startOver));
        return;
    }
    if (view.coach) {
        byId('tag').replaceChildren(...drawCoach(view, {
            play, move, back: goBack, learn: () => openLesson(), wrong: mine.wrong, slip: slip && drawSlip(slip), hand: drawHand(byId('benches')),
        }));
        return;
    }
    const parts = [
        step ? el('p', { class: 'soft count' }, `Step ${step.number} of ${step.total}`) : null,
        el('h2', { id: 'tag-title', tabindex: '-1' }, step ? step.title : slip ? slip.turn : goal.title),
        slip ? drawSlip(slip) : null,
        drawHand(byId('benches')),
        slip ? null : el('p', {}, step ? step.do : goal.detail),
        view.ask ? drawAsk(mine, move) : null,
        slip || !step ? null : el('p', { class: 'soft' }, `Why: ${step.why}`),
        step ? drawPages(step) : null,
        el('button', { type: 'button', id: 'hint', onclick: () => play({ do: 'hint' }) }, '? Hint ', el('kbd', {}, 'H')),
        slip || step ? null : el('p', { class: 'soft' }, costOf(view)),
    ];
    byId('tag').replaceChildren(...parts.filter(Boolean));
}

const panelOf = (id) => byId(`panel-${id}`);
const screenWith = (mine, name) => mine.view.screens.find(({ id }) => panelOf(id).querySelector(`[data-do="${name}"]`));

/** A popup covers its own screen: everything beside it there stops working until it is answered. */
function cover(panel) {
    for (let node = panel.querySelector(DIALOG); node && node !== panel; node = node.parentElement) {
        for (const beside of node.parentElement.children) if (beside !== node) beside.inert = true;
    }
}

function drawPanels(mine, move) {
    const { screens, done } = mine.view;
    for (const { id, name, kind, html } of screens) {
        let panel = panelOf(id);
        if (!panel) {
            panel = el('section', { id: `panel-${id}`, class: `panel ${kind}`, 'aria-label': name });
            byId(kind === 'bench' ? 'benches' : 'panels').append(panel);
        }
        if (mine.html[id] !== html) {
            const typed = [...panel.querySelectorAll('form[data-do]')].map((form) => [form.dataset.do, form.elements.value?.value]);
            const watched = [...panel.querySelectorAll('[data-watch]')].map((each) => each.textContent);
            const stood = standing(panel);
            panel.innerHTML = html;
            if (id in mine.html) moveArrivals(panel, stood);
            for (const [name_, value] of typed) {
                const field = panel.querySelector(`form[data-do="${name_}"]`)?.elements.value;
                if (field && name_ !== move?.do) field.value = value;
            }
            [...panel.querySelectorAll('[data-watch]')].forEach((each, at) => {
                each.classList.toggle('changed', at in watched && watched[at] !== each.textContent);
            });
            cover(panel);
            mine.html[id] = html;
        }
        panel.inert = done;
    }
}

function drawTabs(mine) {
    const { screens } = mine.view;
    byId('tabs').replaceChildren(...screens.map(({ id, name, kind }) => el('button', {
        type: 'button', id: `tab-${id}`, class: kind,
        'aria-pressed': String(id === (phone.matches ? mine.tab : mine.front)),
        onclick: () => {
            bring(mine, id);
            byId(`tab-${id}`).focus();
            settle(mine.near);
        },
    }, name)));
    for (const { id } of screens) {
        panelOf(id).classList.toggle('front', id === mine.front);
        panelOf(id).classList.toggle('now', id === mine.tab);
    }
}

/** Puts one screen in front. On a wide page the bench is always there, so only computers take turns. */
function bring(mine, id) {
    const found = mine.view.screens.find((each) => each.id === id);
    if (!found) return;
    mine.tab = id;
    if (found.kind !== 'bench' || !mine.front) {
        mine.front = found.kind !== 'bench' ? id : mine.view.screens.find((each) => each.kind !== 'bench')?.id ?? null;
    }
    drawTabs(mine);
    mark(mine.view.hint);
}

const shown = (node) => node && node.getClientRects().length > 0 && !node.closest('[inert]');
const controls = (name) => [...byId('page-run').querySelectorAll(`[data-do="${name}"]`)];

/** Dashes and an arrow on the control a hint names. */
function mark(hint) {
    for (const each of document.querySelectorAll('.hinted')) each.classList.remove('hinted');
    const arrow = byId('look-here');
    arrow.hidden = true;
    if (!hint) return;
    const target = controls(hint.do).find(shown) ?? (byId('ask') && run.view.ask?.id === hint.do ? byId('ask') : null);
    if (!target) return;
    target.classList.add('hinted');
    if (!byId('work').contains(target)) return;
    const [box, around] = [target.getBoundingClientRect(), byId('work').getBoundingClientRect()];
    arrow.hidden = false;
    const left = Math.min(box.left - around.left, around.width - arrow.offsetWidth);
    arrow.style.left = `${Math.max(0, left)}px`;
    arrow.style.top = `${box.top - around.top - arrow.offsetHeight - 10}px`;
}

function hintText({ label, value }, isAsk) {
    return isAsk || value == null ? `Next: ${label}` : `Next: ${label}, “${value}”`;
}

function focusOn(control) {
    (control.tagName === 'FORM' ? control.elements.value ?? control : control).focus();
}

/** Keeps the keyboard's place through a redraw: into a new popup, back out of a closed one, else where it was. */
function place(mine, had, move) {
    const popup = [...byId('work').querySelectorAll(POPUP)].find(shown);
    if (popup && !popup.contains(document.activeElement) && (!had.popup || had.within)) {
        if (!had.popup) mine.opener = move?.do;
        focusOn(popup.querySelector('[data-escape]') ?? popup.querySelector(FIELDS));
        return;
    }
    if (document.activeElement !== document.body && shown(document.activeElement)) return;
    if (!had.inside) return;
    const again = (had.id && shown(byId(had.id)) && !byId(had.id).disabled && byId(had.id))
        || (had.do && controls(had.do).find(shown))
        || (had.within && mine.opener && controls(mine.opener).find(shown))
        || (mine.view.ask && byId('ask').querySelector('input, button'))
        || [...byId('benches').querySelectorAll('.target')].find(shown)
        || (mine.taken && controls(mine.taken).find(shown))
        || byId('tag-title');
    focusOn(again);
}

/** After a press beside the coach: the coach finds its place, the work comes into view, and a finished part is cheered. */
function drawnCoached(mine, before, move, stagesDone) {
    settle(mine.near);
    if (!move) return;
    const done = byId('stages').querySelectorAll('.done i');
    if (mine.view.done) {
        window.scrollTo(0, 0);
        burst(document.querySelector('.tag .buddy'));
    } else if (done.length > stagesDone) {
        burst(done[done.length - 1]);
    }
    if (move.do !== 'hint' && move.do !== before?.ask?.id) follow(move.do);
}

function draw(mine, before, move) {
    const { view } = mine;
    const active = document.activeElement;
    const had = {
        id: active.id, do: active.closest('[data-do]')?.dataset.do, inside: !before || byId('page-run').contains(active),
        popup: [...byId('work').querySelectorAll(POPUP)].some(shown), within: Boolean(active.closest(POPUP)),
    };
    const stagesDone = byId('stages').querySelectorAll('.done').length;
    dress(mine);
    drawStages(view);
    drawPanels(mine, move);
    drawTag(mine, move);
    const holding = byId('benches').querySelector('[data-held]')?.textContent ?? '';
    const picked = holding !== mine.holding && holding;
    if (picked) mine.taken = move?.do;
    mine.holding = holding;
    const moved = view.step && view.step.number !== before?.step?.number;
    const pointed = view.hint && screenWith(mine, view.hint.do);
    if (pointed) bring(mine, pointed.id);
    else if (moved) bring(mine, view.step.where);
    else bring(mine, mine.tab ?? view.screens[0].id);
    const isAsk = view.ask?.id === view.hint?.do;
    const next = view.hint && hintText(view.hint, isAsk);
    // Beside the coach the arrow is enough, unless there is something to type or choose.
    if (next) mine.note = view.coach && (isAsk || view.hint.value == null) ? '' : next;
    drawNote();
    if (view.done && !before?.done) byId('tag-title').focus();
    else place(mine, had, move);
    if (view.coach) drawnCoached(mine, before, move, stagesDone);
    reveal(mine);
    if (view.coach && !view.done) {
        say([mine.note || next, picked && `${picked}.`, moved && `Step ${view.step.number}.`, spoken(view, move)].filter(Boolean).join(' '));
        return;
    }
    const news = [mine.note, picked && `${picked}.`, view.ask?.again, view.slip && `${view.slip.tell} ${view.slip.fix ?? ''}`,
        !before && view.goal && !view.done && !view.slip && `${view.goal.title} ${view.goal.detail}`,
        view.done ? byId('tag-title').textContent : moved && `Step ${view.step.number}. ${view.step.title}. ${view.step.do}`];
    say(news.filter(Boolean).join(' '));
}

const work = byId('work');
byId('page-run').addEventListener('click', (event) => {
    const control = event.target.closest('[data-do]');
    if (control?.tagName === 'BUTTON') play({ do: control.dataset.do }, control);
});
work.addEventListener('submit', (event) => {
    event.preventDefault();
    const form = event.target.closest('form[data-do]');
    if (form) play({ do: form.dataset.do, value: form.elements.value.value }, form);
});
work.addEventListener('change', (event) => {
    if (event.target.matches('select[data-do]')) play({ do: event.target.dataset.do, value: event.target.value }, event.target);
});

document.addEventListener('keydown', (event) => {
    if (!run?.view || run.learning || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'Escape') {
        // A popup closes first. The held thing goes down even while a phone shows another tab than the bench.
        const out = [...work.querySelectorAll('[data-escape]')].find(shown) ?? byId('benches').querySelector('[data-escape]');
        if (out) {
            event.preventDefault();
            out.click();
        }
    } else if (event.key.toLowerCase() === 'h' && !event.repeat && !event.target.matches('input:not([type=radio]), select, textarea')) {
        event.preventDefault();
        play({ do: 'hint' });
    } else {
        walk(event);
    }
});
phone.addEventListener('change', () => { if (run?.view) bring(run, run.tab); });

/** The window, the work or the coach changed its size: the arrow and the coach find their places again. */
function refit() {
    if (!run?.view) return;
    mark(run.view.hint);
    settle(run.near);
}
const sizes = new ResizeObserver(refit);
for (const each of [work, document.querySelector('.tag')]) sizes.observe(each);
window.addEventListener('resize', refit);
window.addEventListener('scroll', () => { if (run?.view && isAway()) settle(run.near); }, { passive: true });
