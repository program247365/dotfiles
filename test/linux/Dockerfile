FROM ubuntu:24.04

# ZSH=1: zsh is already on the machine. SUDO=1: the user has passwordless sudo.
ARG ZSH=1
ARG SUDO=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends git sudo curl ca-certificates less vim-tiny python3 \
 && if [ "$ZSH" = 1 ]; then apt-get install -y --no-install-recommends zsh; fi

RUN useradd -m -s /bin/bash dev \
 && if [ "$SUDO" = 1 ]; then echo 'dev ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/dev; fi

USER dev
ENV HOME=/home/dev
WORKDIR /home/dev
