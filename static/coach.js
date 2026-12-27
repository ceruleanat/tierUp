// static/coach.js
// Mitis beside the work: what the coach says, where it stands, and the way through the job at the top.
import { byId, DIALOG, el, FIELDS } from './page.js';

const FACES = Object.fromEntries(['neutral', 'happy', 'thinking'].map((mood) => {
    const face = new Image();
    face.src = `/static/mitis/mitis-${mood}.svg`;
    return [mood, face];
}));
export const LEARN = 'Learn the basics';
const wide = window.matchMedia('(min-width: 1100px)');
const still = window.matchMedia('(prefers-reduced-motion: reduce)');
const EDGE = 8;
const AIR = 10;
const STRIDE = 12;
// How far from the last press the coach may stay before it moves closer.
const NEAR = 260;
const SOLID = `${FIELDS}, svg, img, .bench [role=group], ${DIALOG}, [role=menu], .hinted, .look-here`;

export const buddy = (mood = 'neutral') => el('img', { class: 'buddy', src: FACES[mood].src, alt: '' });
const coach = () => document.querySelector('.tag');
const isOn = () => byId('page-run').matches('.coached:not(.learning, .ended)');

/** Turns {term} and {shown|term} into words that explain themselves when pressed. */
export function words(text, terms, box) {
    return text.split(/(\{[^{}]*\}[.,:;?!]*)/).map((bit) => {
        if (!bit.startsWith('{')) return bit;
        const [inside, after] = bit.slice(1).split('}');
        const [shown, name = shown] = inside.split('|');
        return el('span', { class: 'keep' }, el('button', {
            type: 'button', class: 'term', 'aria-controls': box.id,
            onclick: () => {
                box.hidden = false;
                box.replaceChildren(el('strong', {}, `${name[0].toUpperCase()}${name.slice(1)}: `), terms[name]);
            },
        }, shown), after);
    });
}

const plain = (text) => text.replace(/\{([^{}|]*)(?:\|[^{}]*)?\}/g, '$1');

export function meansBox(id) {
    return el('p', { id, class: 'means', role: 'status', hidden: true });
}

/** The stages as numbered stops, the lesson first; only the one in hand is spelled out. */
export function drawPath(view, learning) {
    const stops = [{ name: LEARN, state: learning ? 'now' : 'done' },
        ...view.stages.map((stage) => (learning ? { ...stage, state: 'todo' } : stage))];
    return stops.map(({ name, state }, at) => el('li', {
        class: `stop ${state}`, title: name, 'aria-current': state === 'now' ? 'step' : null,
    }, el('i', { 'aria-hidden': 'true' }, state === 'done' ? '✓' : String(at + 1)), el('span', { class: state === 'now' ? null : 'unseen' }, name)));
}

const press = (text, onclick, props = {}) => el('button', { type: 'button', onclick, ...props }, text);

const helpLink = (href, text) => el('a', { href, target: '_blank', rel: 'noopener' }, text);

/** The step's help page, or, where a step was only checked against pages, a note saying so with each of them. */
export function drawPages({ link, checked }) {
    if (!checked) return link ? el('p', {}, helpLink(link, 'Read the help page')) : null;
    const pages = checked.pages.flatMap((page, at) => [at ? ' · ' : '', helpLink(page.link, page.name)]);
    return el('p', { class: 'soft', id: 'checked' }, `${checked.note}: `, ...pages);
}

/** The coach's card. `move` is the press just made, or null when a run is only being looked at again. */
export function drawCoach(view, { play, back, learn, move, wrong, slip, hand }) {
    const { coach: says, step, ask } = view;
    const note = move && says.note;
    const mood = note?.good ? 'happy' : note || slip ? 'thinking' : 'neutral';
    const means = meansBox('means');
    const why = el('div', { id: 'why', class: 'why', hidden: true }, el('p', {}, `Why: ${step.why}`), drawPages(step));
    const asksWhy = press('Why?', () => {
        why.hidden = !why.hidden;
        asksWhy.setAttribute('aria-expanded', String(!why.hidden));
    }, { 'aria-expanded': 'false', 'aria-controls': 'why' });
    const title = el('h2', { id: 'tag-title', tabindex: '-1' }, slip ? view.slip.turn : says.task);
    // Read top to bottom: what is going on, then the bold line, then what answers it.
    if (slip) slip.firstChild.after(title);
    return [
        note ? el('p', { class: note.good ? 'verdict good' : 'verdict oops' }, note.good ? '✓ ' : '', note.text) : null,
        el('div', { class: 'top' }, buddy(mood),
            el('p', { class: 'count' }, `Step ${step.number} of ${step.total} · ${slip ? 'A mistake people really make' : step.title}`)),
        slip,
        slip || !says.scene ? null : el('p', { class: 'scene' }, ...words(says.scene, says.terms, means)),
        means, hand,
        slip ? null : title,
        ask && slip ? el('p', {}, ask.prompt) : null,
        ask ? el('div', { id: 'ask', class: 'picks', role: 'group', 'aria-labelledby': 'tag-title' }, ...ask.choices.map((each) => press(each.text,
            () => play({ do: ask.id, value: each.id }), { id: `answer-${each.id}`, class: each.id === wrong ? 'wrong' : null }))) : null,
        why,
        el('div', { class: 'actions' }, press('Back', back, { id: 'back' }), press('Show me where', () => play({ do: 'hint' }), { id: 'hint' }), slip ? null : asksWhy,
            press('Basics', learn, { id: 'learn-again', class: 'link', 'aria-label': 'Go over the Basics again' })),
    ].filter(Boolean);
}

/** The coach's card in one breath, for a screen reader. */
export function spoken(view, move) {
    const { coach: says, slip } = view;
    const now = slip ? [slip.tell, slip.turn, slip.fix] : [plain(says.scene), says.task];
    return [move && says.note?.text, ...now].filter(Boolean).join(' ');
}

/** Every box the coach may not cover: words, controls and drawings, not the empty parts between them. */
function solids() {
    const boxes = [...byId('work').querySelectorAll(SOLID)].map((each) => each.getBoundingClientRect());
    const walk = document.createTreeWalker(byId('work'), NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    while (walk.nextNode()) {
        if (!walk.currentNode.data.trim()) continue;
        range.selectNodeContents(walk.currentNode);
        boxes.push(...range.getClientRects());
    }
    return boxes.filter((box) => box.width && box.height);
}

const hits = (x, y, w, h, box) => x < box.right + AIR && x + w + AIR > box.left && y < box.bottom + AIR && y + h + AIR > box.top;
const gap = (x, y, w, h, spot) => Math.hypot(Math.max(0, spot.x - x - w, x - spot.x), Math.max(0, spot.y - y - h, y - spot.y));

/** Takes the coach off its spot. Done before its layout changes, or the page keeps room for it out there. */
export function letGo() {
    coach().style.transform = '';
    delete coach().dataset.at;
}

/** Stands the coach in empty space, as near as it can to `near` (a spot on the page) and never on top of the work. */
export function settle(near) {
    const card = coach();
    const sheet = isOn() && !wide.matches;
    document.documentElement.style.setProperty('--sheet', sheet ? `${card.offsetHeight + 2 * EDGE}px` : '0px');
    if (!isOn() || sheet) {
        letGo();
        return;
    }
    const around = card.parentElement.getBoundingClientRect();
    const [w, h] = [card.offsetWidth, card.offsetHeight];
    const top = Math.max(EDGE, around.top + EDGE);
    const right = around.right - w - 2 * EDGE;
    const bottom = Math.max(top, Math.min(window.innerHeight, around.bottom) - h - EDGE);
    const target = byId('work').querySelector('.hinted')?.getBoundingClientRect();
    const spot = target ? { x: target.right, y: target.top }
        : near ? { x: near.x - window.scrollX, y: near.y - window.scrollY } : { x: around.left + around.width * 0.55, y: top + 160 };
    const boxes = solids();
    const free = (x, y) => y >= top && y <= bottom && !boxes.some((box) => hits(x, y, w, h, box));
    const at = card.dataset.at?.split(' ').map(Number);
    if (at) {
        const [x, y] = [at[0] + around.left, at[1] + around.top];
        if (free(x, y) && x <= right && gap(x, y, w, h, spot) < NEAR) return;
    }
    let best = { x: right, y: Math.min(bottom, Math.max(top, spot.y)), far: Infinity };
    for (let y = top; y <= bottom; y += STRIDE) {
        for (let x = right; x >= around.left + EDGE; x -= STRIDE) {
            const far = gap(x, y, w, h, spot);
            if (far < best.far && free(x, y)) best = { x, y, far };
        }
    }
    const [x, y] = [Math.round(best.x - around.left), Math.round(best.y - around.top)];
    card.dataset.at = `${x} ${y}`;
    // It walks from place to place, but the first time it is simply there.
    card.style.transition = at ? '' : 'none';
    card.style.transform = `translate(${x}px, ${y}px)`;
}

/** Whether the coach has scrolled off the window. */
export function isAway() {
    if (!isOn() || !wide.matches) return false;
    const box = coach().getBoundingClientRect();
    return box.top < 0 || box.bottom > window.innerHeight;
}

/** Below the wide page the work starts at the top of the window, so more of it is seen over the coach. */
export function clear() {
    if (isOn() && !wide.matches) byId('work').scrollIntoView({ block: 'start' });
}

/** Below the wide page the coach covers the bottom, so what a press changed is brought up above it. */
export function follow(name) {
    if (!isOn() || wide.matches) return;
    const panel = [...document.querySelectorAll('.panel')].find((each) => each.getClientRects().length);
    const popup = panel?.querySelector(DIALOG);
    const anchor = popup ?? panel?.querySelector(`[data-do="${name}"]`) ?? panel?.querySelector(FIELDS);
    if (!anchor) return;
    const { top, bottom } = anchor.getBoundingClientRect();
    const sheet = coach().offsetHeight + 2 * EDGE;
    if (panel.classList.contains('bench') && top > 0 && bottom < window.innerHeight - sheet) return;
    window.scrollTo({ top: Math.max(0, top + window.scrollY - 72), behavior: still.matches ? 'auto' : 'smooth' });
}

/** A few bits of paper from where something was just finished. */
export function burst(from) {
    if (!from || still.matches) return;
    const box = from.getBoundingClientRect();
    const colors = ['var(--sun)', 'var(--done)', 'var(--accent)'];
    for (let at = 0; at < 14; at += 1) {
        const bit = el('i', { class: 'bit', style: `left:${box.left + box.width / 2}px;top:${box.top + box.height / 2}px;background:${colors[at % 3]}` });
        const turn = (at / 14) * 2 * Math.PI;
        document.body.append(bit);
        bit.animate([{ transform: 'none', opacity: 1 },
            { transform: `translate(${Math.cos(turn) * 60}px, ${Math.sin(turn) * 60 + 20}px) rotate(200deg)`, opacity: 0 }],
        { duration: 500, easing: 'cubic-bezier(.23, 1, .32, 1)' }).finished.finally(() => bit.remove());
    }
}
