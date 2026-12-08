alias flushdns="sudo dscacheutil -flushcache;sudo killall -HUP mDNSResponder"
# Pipe my public key to my clipboard.
alias pubkey="more ~/.ssh/id_rsa.pub | pbcopy | echo '=> Public key copied to pasteboard.'"
alias todo="reminders show todo"

# Jira CLI, copying to the clipboard
alias jpsprint='jira sprint list --prev -a$(jira me) --plain --no-headers --columns KEY,SUMMARY | tee >(pbcopy)'
alias jtix='jira sprint list --plain --current -a$(jira me) --columns key,summary --no-headers --order-by priority | tee >(pbcopy)'
