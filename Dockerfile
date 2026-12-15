FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    TERM=xterm-256color \
    PORT=10000

RUN apt-get update \
    && apt-get install -y --no-install-recommends wget ca-certificates tar \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Alpine rootfs + proot (before copying the code so this layer stays cached)
RUN VERSION=$(wget -qO- https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/x86_64/ | grep -oE 'alpine-minirootfs-[0-9.]+-x86_64.tar.gz' | sort -Vu | tail -n 1) && \
    wget -O alpine-minirootfs.tar.gz "https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/x86_64/$VERSION" && \
    mkdir -p alpine-root && \
    tar -xzf alpine-minirootfs.tar.gz -C alpine-root && \
    rm alpine-minirootfs.tar.gz && \
    mkdir -p alpine-root/root/upload && \
    printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > alpine-root/etc/resolv.conf && \
    wget -O proot https://proot.gitlab.io/proot/bin/proot && \
    chmod +x proot

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY xterm_socket ./xterm_socket

EXPOSE 10000

# Set TERMINAL_PASSWORD (and optionally TERMINAL_USER) in Render's environment settings.
CMD ["python", "-m", "xterm_socket", "--upload-dir", "alpine-root/root/upload", "--command", "./proot", "--cmd-args=-0 -r ./alpine-root -w /root -b /dev -b /proc -b /sys /bin/sh"]
