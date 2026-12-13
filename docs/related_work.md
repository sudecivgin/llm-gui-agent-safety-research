# Related work (reading list)

Starting list collected in December 2026. Most entries are arXiv preprints;
read each paper and verify the details before citing. The first task of the
project is to extend this list (search for *defenses* in particular) and
write one paragraph per paper: what it does, and how ProvGuard differs.

## Attacks and benchmarks on mobile GUI agents

| Paper | What it does | Link |
|---|---|---|
| Hijacking JARVIS / Mobile GUI Agents under Real-world Threats | Dynamic attack framework on AndroidWorld using accessibility events; 8 apps, 58 tasks, 500+ attack scenarios | [arXiv 2507.04227](https://arxiv.org/abs/2507.04227) |
| MobileWorldSafety | 142 risk tasks across 13 real Android apps; environmental injection | [arXiv 2608.17659](https://arxiv.org/abs/2608.17659) |
| GhostEI-Bench | Adversarial UI-based environmental injection in dynamic Android emulators | search arXiv |
| DIBench | Decision integrity of mobile agents under deceptive injections | [arXiv 2610.06898](https://arxiv.org/abs/2610.06898) |
| MobileProbe | Adaptive, trajectory-aware red-teaming; malicious text and in-app fake dialogs | [arXiv 2611.16693](https://arxiv.org/abs/2611.16693) |
| MIRAGE | Context-aware visual prompt injection via user-generated content | [arXiv 2605.28116](https://arxiv.org/abs/2605.28116) |
| Not an A11y | Android accessibility data as an indirect prompt-injection channel | [ACM DL](https://dl.acm.org/doi/10.1145/3847320.3847397) |

## Background to read
* AndroidWorld benchmark (the most common environment for these attacks).
* General prompt-injection defenses for LLM agents: instruction hierarchy,
  spotlighting / data marking, dual-LLM and capability-based designs
  (e.g. CaMeL-style information-flow control). ProvGuard is a mobile-specific,
  OS-grounded instance of "mark untrusted data"; position the work against these.
* Web-agent injection benchmarks (pop-up attacks on computer-use agents), for
  comparison with the desktop/web setting.

## Open questions for the literature review
1. Has any work already fed OS-level provenance (package / window type) to
   mobile agents? If yes, what is still missing (gating? utility analysis?
   open models?).
2. Which benchmark has released code that we can run on our hardware?
