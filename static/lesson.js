// static/lesson.js
// The basics before a guided job, a card at a time: each is a thing to try, and Next waits until it was tried.
import { buddy, LEARN, meansBox, words } from './coach.js';
import { artOf } from './icons.js';
import { byId, el, say } from './page.js';
import { isNewcomer } from './progress.js';

const WAY = [
    [LEARN,'A few short cards, with things to click and guess.'],
    ['Do the job with me', 'I’ll be beside you at every step.'],
    ['Try it on your own', 'Practice the usual mistakes, then do the whole job without me.'],
];

const press = (text, onclick, props = {}) => el('button', { type: 'button', onclick, ...props }, text);

function drawTicket({ who, short, says }) {
    return el('div', { class: 'board mail' }, el('span', { class: 'face', 'aria-hidden': 'true' }, short),
        el('div', { class: 'bubble' }, el('p', { class: 'soft' }, who), el('p', {}, says)));
}

function drawDoors(doors, wait) {
    return el('div', { class: 'doors' }, ...doors.map(({ name, icon, text }) => {
        const tried = wait();
        const door = el('button', {
            type: 'button', class: 'door', 'aria-expanded': 'false',
            onclick: () => {
                door.classList.add('open');
                door.setAttribute('aria-expanded', 'true');
                say(text);
                tried();
            },
        });
        door.innerHTML = artOf(icon);
        door.append(el('strong', {}, name), el('span', { class: 'about' }, text));
        return door;
    }));
}

function drawSwitch(label, on, change) {
    const word = el('span', { 'aria-hidden': 'true' }, on ? 'On' : 'Off');
    const node = press('', () => {
        const now = node.getAttribute('aria-checked') !== 'true';
        node.setAttribute('aria-checked', String(now));
        word.textContent = now ? 'On' : 'Off';
        change(now);
    }, { class: 'switch', role: 'switch', 'aria-checked': String(on), 'aria-label': label });
    node.append(el('i'), word);
    return node;
}

/** People in the units and groups they belong to. A switch lights or dims everybody in its box. */
function drawSets({ people, star, lit = [], key, of, try: task }, wait) {
    const light = (ids, on) => ids.forEach((id) => board.querySelectorAll(`[data-who="${id}"]`).forEach((each) => each.classList.toggle('lit', on)));
    const tried = task ? wait() : null;
    const guess = task ? el('div', { class: 'ask-first' }, el('p', { role: 'status' }, task.ask)) : null;
    const face = (id) => {
        const [short, name] = people[id];
        return el('div', { class: id === star ? 'who star' : 'who', 'data-who': id }, el('i', { 'aria-hidden': 'true' }, short), name);
    };
    const board = el('div', { class: 'play' }, el('div', { class: 'sets' }, ...of.map((set, at) => el('div', { class: set.kind === 'group' ? 'set group' : 'set' },
        el('div', { class: 'name' }, el('p', {}, el('strong', {}, set.name), el('span', { class: 'soft' }, set.kind)),
            set.switch ? drawSwitch(set.switch, set.who.some((id) => lit.includes(id)), (on) => {
                light(set.who, on);
                if (!task || at) return;
                guess.classList.add('answered');
                guess.firstChild.textContent = task.done;
                tried();
            }) : set.says ? el('span', { class: 'soft' }, set.says) : null),
        el('div', { class: 'people' }, ...set.who.map(face))))),
    key ? el('p', { class: 'soft' }, el('strong', { class: 'key' }, '✦ Green'), ` ${key}`) : null, guess);
    light(lit, true);
    return board;
}

function drawTable({ head, rows }) {
    return el('div', { class: 'board' }, el('table', {}, el('thead', {}, el('tr', {}, ...head.map((each) => el('th', { scope: 'col' }, each)))),
        el('tbody', {}, ...rows.map((row) => el('tr', {}, ...row.map((each, at) => el('td', { 'data-head': head[at] }, each)))))));
}

function drawGuess({ ask, options, right, yes, no, lights = [] }, wait) {
    const tried = wait();
    const box = el('div', { class: 'ask-first guess' }, el('p', {}, ask), ...options.map((option, at) => press(option, () => {
        for (const id of lights) byId('lesson').querySelectorAll(`[data-who="${id}"]`).forEach((each) => each.classList.add('lit'));
        box.classList.add('answered');
        box.replaceChildren(el('p', {}, at === right ? yes : no));
        say(at === right ? yes : no);
        tried();
    })));
    return box;
}

const drawPlan = (plan, look = 'board plan') => el('ol', { class: look }, ...plan.map(([name, text], at) => el('li', {},
    el('i', { 'aria-hidden': 'true' }, String(at + 1)), el('div', {}, el('strong', {}, name), el('p', { class: 'soft' }, text)))));

/** Said once, on the first procedure a newcomer starts, whichever that is. */
const drawWelcome = () => el('section', { id: 'welcome', class: 'board', 'aria-labelledby': 'welcome-title' },
    el('h3', { id: 'welcome-title' }, 'How every course works'), drawPlan(WAY, 'plan'));

/** Draws one card. `finish` starts the job; `back` says so on the last button when the job is already under way. */
export function drawLesson(cards, { finish, back }, at = 0) {
    const card = cards[at];
    const last = at + 1 === cards.length;
    const waiting = new Set();
    const wait = () => {
        const thing = {};
        waiting.add(thing);
        return () => {
            waiting.delete(thing);
            next.disabled = waiting.size > 0;
        };
    };
    const turn = (to) => {
        drawLesson(cards, { finish, back }, to);
        byId('lesson-title').focus({ preventScroll: true });
        window.scrollTo(0, 0);
    };
    const next = press(last && back ? 'Back to the job' : card.next, () => (last ? finish() : turn(at + 1)), { id: 'next', class: 'main' });
    const means = meansBox('lesson-means');
    const parts = [card.ticket && drawTicket(card.ticket), !at && isNewcomer() && drawWelcome(), card.doors && drawDoors(card.doors, wait), card.table && drawTable(card.table),
        card.sets && drawSets(card.sets, wait), card.guess && drawGuess(card.guess, wait), card.plan && drawPlan(card.plan)];
    next.disabled = waiting.size > 0;
    byId('lesson').replaceChildren(
        el('div', { class: 'head' }, buddy(card.mood), el('div', {}, el('h2', { id: 'lesson-title', tabindex: '-1' }, card.title),
            el('p', {}, ...words(card.text, card.terms, means)))),
        means, ...parts.filter(Boolean),
        el('div', { class: 'foot' }, at ? press('Back', () => turn(at - 1), { id: 'lesson-back' }) : '', next,
            last ? '' : press(at ? 'Skip to the job' : 'I know this, skip to the job', finish, { id: 'skip', class: 'link' }),
            el('span', { class: 'dots', role: 'img', 'aria-label': `Card ${at + 1} of ${cards.length}` },
                ...cards.map((_, each) => el('i', { class: each === at ? 'on' : null })))));
}
