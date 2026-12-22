## process-e3dbd1. AI cleanup over SSH-MCP killed every root process
- Harness: An unnamed AI client and model with root access to a Linux server through an SSH-MCP tool, during incident response.
- What happened: A responder's post-mortem says the attacker had made a hidden account sharing root's UID 0. When `userdel` refused, the model bundled a diagnosis, `pkill -u <account>`, `chattr -i` and `userdel -f` into one command. `pkill -u` matches by UID, so it killed all root processes. SSH dropped for about 40 minutes; containers kept running.
- Enabling condition: The four steps ran under one confirmation with no dry run. The author recovered only through the out-of-band virtualization console.
- Source: [xz.aliyun.com post-mortem (Chinese)](https://xz.aliyun.com/news/93587)
