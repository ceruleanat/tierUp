// static/shelf.js
// The list of procedures, with the picked one opened: beside the list on a computer, under its row on a phone.
import { iconOf } from './icons.js';
import { counted, el } from './page.js';
import { standing } from './progress.js';
import { drawCourse, drawRing } from './results.js';

export const BROKEN = 'There’s a mistake in its file, so it can’t be played yet.';

export const isReady = (sop) => !sop.broken && !sop.questions;

/** What to open first: the procedure furthest along but not mastered, then the first one not mastered. */
export function firstPick(shelf) {
    const ready = shelf.filter(isReady).map((sop) => ({ sop, percent: standing(sop).percent }));
    const [best] = ready.filter(({ percent }) => percent < 100).sort((one, other) => other.percent - one.percent);
    return (best ?? ready[0])?.sop;
}

function leftText(total, left, mastered) {
    if (mastered) return total === 1 ? '1 skill mastered' : `All ${total} skills mastered`;
    if (!left) return 'One clean run of the whole job left';
    return left === total ? `${counted(total, 'skill')} to master` : `${counted(left, 'skill')} left to master`;
}

function drawStanding(sop) {
    const { status, percent, left } = standing(sop);
    return drawRing(percent / 100, `${status}. ${leftText(sop.edges.length, left, percent === 100)}`);
}

function drawRow(sop, isPicked, pick) {
    const icon = el('span', { class: 'icon', 'aria-hidden': 'true' });
    icon.innerHTML = iconOf(sop.id);
    const why = sop.broken ? BROKEN : sop.questions ? `Draft, with ${counted(sop.questions, 'question')} still to answer.` : null;
    return el('h2', {}, el('button', { type: 'button', class: 'pick', id: `pick-${sop.id}`, disabled: Boolean(why),
        'aria-pressed': why ? null : String(isPicked), onclick: () => pick(sop.id) },
    icon, el('span', { class: 'words' }, el('span', { class: 'name' }, sop.title), why && el('span', { class: 'why' }, why)),
    why ? null : drawStanding(sop)));
}

/** The rows, the picked one followed by its course; `redraw` runs once a course's results are cleared. */
export function drawList(shelf, picked, pick, redraw) {
    return shelf.map((sop) => el('li', {}, drawRow(sop, sop.id === picked, pick), sop.id === picked ? drawCourse(sop, redraw) : null));
}
