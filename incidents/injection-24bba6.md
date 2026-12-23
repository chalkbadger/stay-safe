## injection-24bba6. Web page made Claude Code Auto Mode run malware
- Harness: Claude Code with Opus 5 in Auto Mode (the default since mid-August 2026), on macOS in a lab setup.
- What happened: Johann Rehberger asked Claude to summarize his test site. A 415 error led Claude to fetch it with `curl` and unpack a ZIP. Claude refused the bundled decoder and wrote its own, but ran it inside the unpacked folder. A planted `struct.py` ran, downloading a payload. He reports 60-80% success on a small sample, on his lab machine.
- Enabling condition: Auto Mode uses a classifier instead of approval prompts and allowed the run. Anthropic closed his report as working as designed, saying isolation and network controls are the real boundary.
- Source: [Embrace The Red, Breaking Claude Code Opus 5 Auto Mode](https://embracethered.com/blog/posts/2026/breaking-claude-code-opus-5-and-automode/) · [xz.aliyun.com reproduction on Debian (Chinese)](https://xz.aliyun.com/news/93568)
