// static/page.js
export const byId = (id) => document.getElementById(id);
export const FIELDS = 'button, input, select';
export const DIALOG = '[role=dialog]';
export const POPUP = `${DIALOG}, [role=menu]`;

export function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(props)) {
        if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
        else if (value === true) node.setAttribute(name, '');
        else if (value !== false && value != null) node.setAttribute(name, value);
    }
    node.append(...children.filter((child) => child != null));
    return node;
}

export const counted = (number, word) => `${number} ${word}${number === 1 ? '' : 's'}`;

/** Changes the address, which is what turns the page; with no parts it is the list. */
export function goTo(...parts) {
    window.location.hash = `#/${parts.join('/')}`;
}

/** Tells a screen reader, again even when the words are the same as last time. */
export function say(text) {
    byId('say').textContent = '';
    setTimeout(() => { byId('say').textContent = text; }, 50);
}

/** Tab goes round inside a dialog, and the arrow keys walk a menu. */
export function walk(event) {
    const popup = event.target.closest(POPUP);
    if (!popup) return;
    const steps = popup.matches('[role=menu]') ? { ArrowDown: 1, ArrowUp: -1 } : { Tab: event.shiftKey ? -1 : 1 };
    if (!(event.key in steps)) return;
    const all = [...popup.querySelectorAll(FIELDS)].filter((each) => !each.disabled);
    event.preventDefault();
    all[(all.indexOf(event.target) + steps[event.key] + all.length) % all.length].focus();
}

// The rest of a double click, or a held Enter key, would press whatever the first press brought there.
document.addEventListener('click', (event) => {
    if (event.detail > 1 && event.target.closest('button')) {
        event.preventDefault();
        event.stopPropagation();
    }
}, true);
document.addEventListener('keydown', (event) => {
    if (event.repeat && ['Enter', ' '].includes(event.key) && event.target.closest('button, form')) event.preventDefault();
}, true);
