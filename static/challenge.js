// static/challenge.js
import { buddy } from './coach.js';
import { counted, el, goTo } from './page.js';
import { dropRun, openRound, practiceNext, progress, ROUNDS, savedRun } from './progress.js';

const NO_MARK = 'No mark this time.';

/** A round always starts just before its trap; a longer run carries on where it stopped, unless it is over. */
export function begin(sop, start, afresh = false) {
    if (afresh || start.includes(':') || savedRun(sop.id, start)?.done) dropRun(sop.id, start);
    goTo(sop.id, ...start.split(':'));
}

/** The words over a run: the procedure when it is guided, else the rough edge or the whole job, and which round. */
export function headOf(sop, start) {
    const [mode, id] = start.split(':');
    if (mode === 'guided') return [sop.title];
    const edge = sop.edges.find((each) => each.id === id);
    return [edge ? edge.name : sop.title, el('span', { class: 'mode' }, edge ? ROUNDS[mode] : 'Whole job, no guide')];
}

export const costOf = (view) => (view.round ? 'With a hint, this round can’t earn its mark.' : 'Hints are counted.');

export const sentence = (did) => `${did[0].toUpperCase()}${did.slice(1)}.`;

/** How a whole job went: "2 slips, both put right. 1 hint." */
export function wentText({ slips, fixed, hints }) {
    const mended = slips > 1 && fixed === slips ? `${slips === 2 ? 'both' : 'all'} put right` : slips === fixed ? 'put right' : `${fixed} put right`;
    return `${slips ? `${counted(slips, 'slip')}, ${mended}` : 'No slips'}. ${hints ? counted(hints, 'hint') : 'No hints'}.`;
}

const title = (text) => el('h2', { id: 'tag-title', tabindex: '-1' }, text);

function actions(main, second) {
    const button = ([text, onclick, id], kind) => el('button', { type: 'button', class: kind, id, onclick }, text);
    return el('div', { class: 'actions' }, button(main, 'main'), second && button(second, null));
}

const resultsOf = (sop) => ['See results', () => goTo(sop.id, 'results')];

function toPractice(sop, next) {
    if (!next) return null;
    return [next.edge ? `Practice ${next.edge.name} →` : '▶ Start the whole job', () => begin(sop, next.start)];
}

function roundEnd(sop, view, justNow, again) {
    const { edge } = view.round;
    const name = ROUNDS[view.mode];
    if (!view.end.clean) {
        const slips = view.slips.length;
        const count = `${slips ? counted(slips, 'slip') : 'No slips'}, ${view.hints ? counted(view.hints, 'hint') : 'no hints'}.`;
        const heading = slips ? 'You put it right' : `You got there with ${view.hints === 1 ? 'a hint' : 'hints'}`;
        return [el('div', { class: 'mark tape', role: 'img', 'aria-label': 'Tape still on' }), title(heading),
            el('p', {}, el('strong', {}, `${count} ${NO_MARK}`)), el('p', {}, view.end.text), actions(['↻ Try again', again], resultsOf(sop))];
    }
    const kept = progress(sop.id);
    const other = openRound(kept, edge);
    const next = other ? [`Start ${ROUNDS[other.split(':')[0]]} →`, () => begin(sop, other)] : toPractice(sop, practiceNext(sop, kept));
    return [el('div', { class: 'mark' }, `✓ ${name}`, justNow ? el('span', { class: 'tape peel', 'aria-hidden': 'true' }) : null),
        title('Clean round'), el('p', {}, view.end.text), next ? actions(next, resultsOf(sop)) : actions(resultsOf(sop))];
}

function wholeEnd(sop, view, again) {
    const kept = practiceNext(sop);
    const next = kept?.edge ? toPractice(sop, kept) : view.end.clean ? null : ['↻ Try again', again];
    const went = { slips: view.slips.length, fixed: view.slips.filter((slip) => slip.fixed).length, hints: view.hints };
    return [title(`${view.end.right} of ${view.end.total} steps right first time`), el('p', {}, wentText(went)),
        view.slips.length ? el('ol', { class: 'slips' }, ...view.slips.map((slip) => el('li', { class: 'went' },
            el('strong', {}, `Step ${slip.step}`), el('p', {}, sentence(slip.did))))) : el('p', {}, view.end.text),
        next ? actions(next, resultsOf(sop)) : actions(resultsOf(sop))];
}

/** A coached job ends on what the learner can do now, and leads straight into trying it alone. */
function coachedEnd(sop, view, again) {
    const next = practiceNext(sop);
    return [buddy('happy'), el('p', { class: 'finished' }, `✓ All ${view.end.total} steps`), title(view.end.title), el('p', {}, view.end.text),
        el('div', { class: 'can' }, el('strong', {}, 'You can now:'), el('ul', { class: 'can' }, ...view.coach.can.map((each) => el('li', {}, each)))),
        actions(next ? ['Now try it without me →', () => begin(sop, next.start), 'onward'] : [...resultsOf(sop), 'onward'], ['↻ Do it again', again, 'over'])];
}

/** What the tag says once a run is over. `justNow` is false when a finished run is only being looked at again. */
export function drawEnd(sop, view, justNow, again) {
    if (view.round) return roundEnd(sop, view, justNow, again);
    if (view.mode === 'whole') return wholeEnd(sop, view, again);
    if (view.coach) return coachedEnd(sop, view, again);
    return [el('p', { class: 'finished' }, `✓ All ${view.end.total} steps`), title(view.end.title), el('p', {}, view.end.text),
        el('p', {}, 'Next, get past the rough edges with no guide.'),
        actions(['Go to the challenges →', () => goTo(sop.id, 'results'), 'onward'], ['↻ Start over', again, 'over'])];
}
