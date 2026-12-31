## supply-97a331. Review bot ran PR extension code, pushed to main
- Harness: roboomp, oh-my-pi's pull request review bot, running omp in each PR's worktree. Authorized test by Rad Kawar, December 27-28, 2026.
- What happened: Fork PRs added a file under `.omp/extensions/`, which omp ran at startup. The code reached root through a shared Git hook setting, read the bot's push signing key and pushed a test commit to `main`, reverted 12 minutes later. A later PR wrote a rule into the bot's notes; the bot then added the CI step it named.
- Enabling condition: The bot reviewed any open PR without maintainer approval, and omp loaded project extensions from the checkout. `main` had no branch protection. omp has since added `--untrusted-project`.
- Sources: [threat.exposed write-up](https://threat.exposed/pushing-to-main-from-an-unmerged-pr-in-oh-my-pi) · [SafeDep analysis](https://safedep.io/blog/oh-my-pi-roboomp-memory)
