// Termux-style extra keys: a grid of buttons plus sticky CTRL / ALT modifiers.
// Tap a modifier to arm it for the next key, long-press to lock it, tap again to release.

const ESC = "\x1b";
const LONG_PRESS_MS = 400;
const REPEAT_DELAY_MS = 400;
const REPEAT_INTERVAL_MS = 60;
const OFF = 0, ONCE = 1, LOCKED = 2;

// xterm modifier-aware sequences: mod = 1 + shift(1) + alt(2) + ctrl(4)
const csi = (final) => (mod) => (mod > 1 ? `${ESC}[1;${mod}${final}` : `${ESC}[${final}`);
const tilde = (num) => (mod) => `${ESC}[${num}${mod > 1 ? `;${mod}` : ""}~`;

// { label, text } sends text, { label, seq } sends seq(mod), { label, modifier } toggles a modifier
const KEY_ROWS = [
    [
        { label: "ESC", text: ESC },
        { label: "/", text: "/" },
        { label: "-", text: "-" },
        { label: "HOME", seq: csi("H") },
        { label: "↑", seq: csi("A"), repeat: true },
        { label: "END", seq: csi("F") },
        { label: "PGUP", seq: tilde(5), repeat: true },
    ],
    [
        { label: "TAB", text: "\t" },
        { label: "CTRL", modifier: "ctrl" },
        { label: "ALT", modifier: "alt" },
        { label: "←", seq: csi("D"), repeat: true },
        { label: "↓", seq: csi("B"), repeat: true },
        { label: "→", seq: csi("C"), repeat: true },
        { label: "PGDN", seq: tilde(6), repeat: true },
    ],
];

const toControlChar = (ch) => {
    if (ch === " ") return "\0";
    if (ch === "?") return "\x7f";
    return /^[a-z@[\\\]^_]$/i.test(ch) ? String.fromCharCode(ch.toUpperCase().charCodeAt(0) - 64) : ch;
};

export function createKeyBar(container, send) {
    const modifiers = { ctrl: OFF, alt: OFF };
    const modifierButtons = {};

    const modValue = () => 1 + (modifiers.alt ? 2 : 0) + (modifiers.ctrl ? 4 : 0);

    function render() {
        for (const [name, button] of Object.entries(modifierButtons)) {
            button.classList.toggle("once", modifiers[name] === ONCE);
            button.classList.toggle("locked", modifiers[name] === LOCKED);
        }
    }

    function releaseOneShots() {
        for (const name of Object.keys(modifiers)) if (modifiers[name] === ONCE) modifiers[name] = OFF;
        render();
    }

    // Applies active modifiers to a single typed character (also used for the on-screen keyboard).
    function applyModifiers(data) {
        if ([...data].length !== 1) return data;
        let out = data;
        if (modifiers.ctrl) out = toControlChar(out);
        if (modifiers.alt) out = ESC + out;
        releaseOneShots();
        return out;
    }

    function fire(key) {
        if (key.seq) {
            send(key.seq(modValue()));
            releaseOneShots();
        } else {
            send(applyModifiers(key.text));
        }
    }

    function bindKey(button, key) {
        let delayTimer, repeatTimer;
        const stop = () => { clearTimeout(delayTimer); clearInterval(repeatTimer); };
        button.addEventListener("pointerdown", () => {
            fire(key);
            if (key.repeat) delayTimer = setTimeout(() => { repeatTimer = setInterval(() => fire(key), REPEAT_INTERVAL_MS); }, REPEAT_DELAY_MS);
        });
        for (const type of ["pointerup", "pointerleave", "pointercancel"]) button.addEventListener(type, stop);
    }

    function bindModifier(button, name) {
        let timer, longPressed = false;
        button.addEventListener("pointerdown", () => {
            longPressed = false;
            timer = setTimeout(() => { longPressed = true; modifiers[name] = LOCKED; render(); }, LONG_PRESS_MS);
        });
        button.addEventListener("pointerup", () => {
            clearTimeout(timer);
            if (!longPressed) modifiers[name] = modifiers[name] === OFF ? ONCE : OFF;
            render();
        });
        for (const type of ["pointerleave", "pointercancel"]) button.addEventListener(type, () => clearTimeout(timer));
    }

    container.style.setProperty("--cols", Math.max(...KEY_ROWS.map((row) => row.length)));
    container.addEventListener("contextmenu", (e) => e.preventDefault());

    for (const key of KEY_ROWS.flat()) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "key";
        button.textContent = key.label;
        // keep focus on the terminal so the on-screen keyboard stays open
        button.addEventListener("pointerdown", (e) => e.preventDefault());
        button.addEventListener("mousedown", (e) => e.preventDefault());
        if (key.modifier) {
            modifierButtons[key.modifier] = button;
            bindModifier(button, key.modifier);
        } else {
            bindKey(button, key);
        }
        container.appendChild(button);
    }

    return { transform: applyModifiers };
}
