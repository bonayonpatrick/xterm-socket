import { createKeyBar } from "./keybar.js";

const RESIZE_DEBOUNCE_MS = 50;

const statusEl = document.getElementById("status");

const term = new Terminal({ cursorBlink: true, macOptionIsMeta: true, scrollback: 5000 });
const fit = new FitAddon.FitAddon();
term.loadAddon(fit);
term.loadAddon(new WebLinksAddon.WebLinksAddon());
term.open(document.getElementById("terminal"));

const socket = io("/pty");
const sendInput = (input) => socket.emit("pty-input", { input });
const keybar = createKeyBar(document.getElementById("keybar"), sendInput);

const setStatus = (state) => { statusEl.className = state; };
const debounce = (fn, ms) => { let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); }; };

function fitToScreen() {
    try { fit.fit(); } catch { return; }
    if (socket.connected) socket.emit("resize", { cols: term.cols, rows: term.rows });
}

// Track the visible area so the key bar stays above the on-screen keyboard.
function syncViewport() {
    document.body.style.height = `${window.visualViewport?.height ?? window.innerHeight}px`;
    fitToScreen();
}

// ctrl+shift+c / ctrl+shift+x copy the selection (plain ctrl+c is SIGINT); paste is handled natively.
term.attachCustomKeyEventHandler((e) => {
    if (e.type !== "keydown" || !e.ctrlKey || !e.shiftKey || !["c", "x"].includes(e.key.toLowerCase())) return true;
    navigator.clipboard.writeText(term.getSelection()).catch(() => {});
    return false;
});

term.onData((data) => sendInput(keybar.transform(data)));

socket.on("pty-output", ({ output }) => term.write(output));
socket.on("connect", () => { setStatus("connected"); fitToScreen(); });
socket.on("disconnect", () => setStatus("disconnected"));
socket.on("connect_error", () => setStatus("disconnected"));

const onResize = debounce(syncViewport, RESIZE_DEBOUNCE_MS);
window.addEventListener("resize", onResize);
window.visualViewport?.addEventListener("resize", onResize);

syncViewport();
term.focus();
