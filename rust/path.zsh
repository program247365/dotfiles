# Programs from `cargo install`, such as livediff. rustup's installer puts this
# folder on PATH itself; Homebrew's rust doesn't.
if [[ -d "$HOME/.cargo/bin" && ":$PATH:" != *":$HOME/.cargo/bin:"* ]]; then
  export PATH="$PATH:$HOME/.cargo/bin"
fi
