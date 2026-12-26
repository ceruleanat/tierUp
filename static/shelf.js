// static/shelf.js
// The cards of the procedure list.
import { begin } from './challenge.js';
import { iconOf } from './icons.js';
import { counted, el, goTo } from './page.js';
import { guidedRun, standing } from './progress.js';
import { CHANGED } from './run.js';

export const BROKEN = 'There’s a mistake in its file, so it can’t be played yet.';

function drawHead(sop, about) {
    const icon = el('span', { class: 'icon', 'aria-hidden': 'true' });
    icon.innerHTML = iconOf(sop.id);
    return el('div', { class: 'head' }, icon, el('div', {}, el('h2', { id: `title-${sop.id}` }, sop.title), el('p', {}, about)));
}

function drawUnready(sop) {
    const why = sop.broken ? BROKEN : `Draft, with ${counted(sop.questions, 'question')} still to answer.`;
    return el('li', { class: 'card draft' }, drawHead(sop, why),
        el('div', { class: 'actions' }, el('button', { type: 'button', class: 'main', disabled: true }, 'Not ready to learn')));
}

function leftText(total, left, mastered) {
    if (mastered) return total === 1 ? '1 skill mastered' : `All ${total} skills mastered`;
    if (!left) return 'One clean run of the whole job left';
    return left === total ? `${counted(total, 'skill')} to master` : `${counted(left, 'skill')} left to master`;
}

/** Draws where the learner stands, in words and as a bar that is full only when the procedure is mastered. */
function drawStanding(sop) {
    const { status, percent, left } = standing(sop);
    const words = leftText(sop.edges.length, left, percent === 100);
    return [
        el('div', { class: 'where' }, el('span', { class: 'status' }, status), el('span', { class: 'left' }, words)),
        el('div', { class: 'meter', role: 'progressbar', 'aria-label': `Progress in ${sop.title}`, 'aria-valuemin': 0,
            'aria-valuemax': 100, 'aria-valuenow': percent, 'aria-valuetext': `${status}. ${words}` }, el('i', { style: `width: ${percent}%` })),
    ];
}

export function drawCard(sop) {
    if (sop.broken || sop.questions) return drawUnready(sop);
    const { step, changed, learned } = guidedRun(sop);
    const going = step > 1;
    const button = (kind, text, onclick, id) => el('button', { type: 'button', class: kind, id, onclick, 'aria-describedby': `title-${sop.id}` }, text);
    return el('li', { class: 'card' },
        drawHead(sop, changed ? CHANGED : `${counted(sop.steps, 'step')} at ${sop.place}`),
        ...drawStanding(sop),
        el('div', { class: 'actions' },
            button('main', going ? `Continue at step ${step}` : learned ? 'Learn it again' : 'Start', () => begin(sop, 'guided'), `learn-${sop.id}`),
            button('quiet', 'Challenges and results', () => goTo(sop.id, 'results')),
            going ? button('link', 'Start over', () => begin(sop, 'guided', true)) : null));
}
