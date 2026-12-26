// static/results.js
import { begin, sentence, wentText } from './challenge.js';
import { byId, el, say } from './page.js';
import { clear, isMastered, practiceNext, progress, ROUNDS, savedRun } from './progress.js';

/** A card's small line, its headline, a sentence, and its button. */
function drawCard(kind, over, head, text, ...buttons) {
    return el('section', { class: `box ${kind}` }, el('p', { class: 'over' }, over), el('h2', {}, head), text && el('p', {}, text),
        buttons.length ? el('div', { class: 'actions' }, ...buttons) : null);
}

const press = (text, onclick, props = {}) => el('button', { type: 'button', onclick, ...props }, text);

const isTried = (kept, edge) => Boolean(kept.marks[edge] || kept.slips[edge]);
const isMarked = (kept, edge, round) => kept.marks[edge]?.[round] === true;

function standing(kept, edge) {
    if (isMastered(kept, edge)) return 'Mastered';
    if (Object.keys(ROUNDS).some((round) => isMarked(kept, edge, round))) return 'Half done';
    return isTried(kept, edge) ? 'Not mastered' : 'Not tried';
}

function drawNext(sop, kept) {
    const none = !kept.learned && !kept.whole && !sop.edges.some(({ id }) => isTried(kept, id));
    if (none) {
        return drawCard('next', 'Start here', 'Learn the job first', `Nothing tried yet. The guide walks you through all ${sop.steps} steps.`,
            press('▶ Open guided mode', () => begin(sop, 'guided'), { class: 'main' }));
    }
    const next = practiceNext(sop, kept);
    if (!next) return drawCard('next can', 'You can do this job', 'Every skill mastered, and one clean run', 'Come back any time to stay sharp.');
    if (!next.edge) {
        return drawCard('next', 'One thing left', 'Do the whole job cleanly', 'That means no slips and no hints.',
            ...wholeButtons(sop, '▶ Start the whole job', 'main'));
    }
    const { id, name } = next.edge;
    const why = { 'Half done': 'One round to go.', 'Not mastered': 'No mark on it yet.', 'Not tried': 'You haven’t tried this one yet.' };
    return drawCard('next', 'Practice next', name, kept.slips[id] ? sentence(kept.slips[id].did) : why[standing(kept, id)],
        press(`▶ Start ${ROUNDS[next.start.split(':')[0]]}`, () => begin(sop, next.start), { class: 'main' }));
}

function wholeButtons(sop, text, kind) {
    const going = savedRun(sop.id, 'whole');
    const start = (afresh) => () => begin(sop, 'whole', afresh);
    if (!going || going.done || going.version !== sop.version) return [press(text, start(true), { id: 'whole', class: kind })];
    return [press('▶ Continue', start(false), { id: 'whole', class: kind }), press('↻ Start over', start(true), { class: 'link' })];
}

function drawWhole(sop, kept) {
    const over = 'Whole job, no guide';
    // The dark card starts the whole job itself once nothing else is left to practice.
    const buttons = practiceNext(sop, kept)?.start === 'whole' ? [] : wholeButtons(sop, kept.whole ? '↻ Do it again' : '▶ Try it');
    return kept.whole
        ? drawCard('whole', over, `${kept.whole.right} of ${kept.whole.total} steps right first time`, wentText(kept.whole), ...buttons)
        : drawCard('whole', over, 'Your accuracy goes here', `Do all ${sop.steps} steps on your own.`, ...buttons);
}

function drawEdge(sop, kept, { id, name }) {
    const stands = standing(kept, id);
    const { [id]: slip } = kept.slips;
    return el('li', { class: 'edge' },
        el('span', { class: `strip ${stands.toLowerCase().replace(' ', '-')}`, role: 'img', 'aria-label': stands }),
        el('div', {}, el('h2', {}, name), slip ? el('p', { class: 'soft' }, `Last slip: ${slip.did}.`)
            : stands === 'Not tried' ? el('p', { class: 'soft' }, 'Not tried yet') : null),
        ...Object.entries(ROUNDS).map(([round, label]) => {
            const marked = isMarked(kept, id, round);
            return press(marked ? `✓ ${label}` : label, () => begin(sop, `${round}:${id}`),
                { id: `${round}-${id}`, class: marked ? 'marked' : null, 'aria-describedby': `edge-${id}` });
        }), el('span', { id: `edge-${id}`, hidden: true }, name));
}

function drawClear(sop, asking) {
    const redraw = (next) => {
        byId('clear').replaceWith(drawClear(sop, next));
        byId('clear').querySelector(next ? '[data-keep]' : 'button').focus();
    };
    if (!asking) return el('div', { id: 'clear', class: 'clear' }, press('✕ Clear these results', () => redraw(true), { class: 'link' }));
    const wipe = () => {
        clear(sop.id);
        drawResults(sop);
        byId('results-title').focus();
        say('Cleared.');
    };
    return el('div', { id: 'clear', class: 'clear', role: 'group', 'aria-labelledby': 'clear-words' },
        el('p', { id: 'clear-words' }, `Clear every mark and run for ${sop.title}? You can’t undo this.`),
        press('✕ Clear', wipe, { class: 'danger' }), press('Keep them', () => redraw(false), { 'data-keep': true, 'aria-describedby': 'clear-words' }));
}

export function drawResults(sop) {
    const kept = progress(sop.id);
    const any = kept.learned || kept.whole || [kept.runs, kept.marks, kept.slips].some((each) => Object.keys(each).length);
    document.title = `Results · ${sop.title} · Tier Up`;
    byId('results-title').textContent = sop.title;
    byId('results').replaceChildren(el('div', { class: 'boxes' }, drawNext(sop, kept), drawWhole(sop, kept)),
        el('ul', { class: 'edges' }, ...sop.edges.map((edge) => drawEdge(sop, kept, edge))), any ? drawClear(sop, false) : '');
}
