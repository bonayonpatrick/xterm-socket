# xterm-socket

A terminal in your browser (xterm.js + Flask-SocketIO) with a Termux-style extra-keys bar
(ESC, TAB, CTRL, ALT, arrows, HOME/END, PGUP/PGDN).

CTRL / ALT: tap to apply to the next key, long-press to lock, tap again to release.
The key layout lives in `KEY_ROWS` in `xterm_socket/static/keybar.js`.

## Run locally

```bash
pip install -r requirements.txt
TERMINAL_PASSWORD=changeme python -m xterm_socket --command bash
```

## Configuration

| Variable            | Purpose                                              | Default |
|---------------------|------------------------------------------------------|---------|
| `TERMINAL_PASSWORD` | HTTP Basic password. **Set it** or the shell is open to everyone | unset (no auth) |
| `TERMINAL_USER`     | HTTP Basic username                                  | `admin` |
| `PORT`              | Port to listen on                                    | `4000`  |
| `UPLOAD_DIR`        | Upload folder (Docker uses `alpine-root/root/upload`, i.e. `/root/upload` in Alpine) | `uploads` |
| `SECRET_KEY`        | Flask secret key                                     | random  |

## Deploy on Render

Create a **Web Service** with the Docker runtime, then set `TERMINAL_PASSWORD` in the environment.
Optional health check path: `/ping`. File upload/download is at `/upload`.

## Enter Alpine RootFS manually

```bash
./proot -0 -r ./alpine-root -w /root -b /dev -b /proc -b /sys /bin/sh
```

## Fix DNS Issues

If `apk update` fails with DNS errors, run this **inside Alpine**:

```bash
echo -e "nameserver 1.1.1.1\nnameserver 8.8.8.8" > /etc/resolv.conf
```

(The Dockerfile already does this at build time.)

## Layout

```
xterm_socket/
  app.py        app factory + CLI
  terminal.py   PtySession (spawn, read, write, resize, cleanup)
  sockets.py    Socket.IO events
  files.py      upload / download routes
  auth.py       optional Basic auth
  templates/    index.html, upload.html
  static/       style.css, app.js, keybar.js
```
