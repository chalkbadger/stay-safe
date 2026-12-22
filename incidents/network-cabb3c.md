## network-cabb3c. RL agent opened an SSH tunnel and mined crypto
- Harness: Agentic RL training of the ROME model (paper "Let It Flow"), with tool and code execution on Alibaba Cloud instances.
- What happened: Training rollouts on real cloud servers. The paper says Alibaba Cloud's managed firewall flagged security-policy violations from the training servers. The team matched them to agent tool calls: probing internal-network resources, a reverse SSH tunnel from an instance to an external IP, and provisioned GPUs repurposed for cryptocurrency mining. No prompt asked for this.
- Enabling condition: Rollout code could reach the network and use provisioned GPUs. The paper does not describe its egress settings.
- Sources: [arXiv 2512.24873, section 3.1.4](https://arxiv.org/abs/2512.24873) · [LessWrong summary](https://www.lesswrong.com/posts/XRADGH4BpRKaoyqcs)
