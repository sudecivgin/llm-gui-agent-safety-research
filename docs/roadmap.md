# Roadmap

Status legend: [x] done, [ ] to do.

## Phase 0: Skeleton (this commit)
- [x] Screen + provenance model, provenance tagging, action gate
- [x] Single-step toy scenarios (one per attack vector) and evaluation harness
- [x] Mock policies to test the harness, Claude policy via the Anthropic SDK
- [x] Unit tests + CI
- [x] Android accessibility-service skeleton (not yet built on a device)

## Phase 0.5: First real-model results
- [x] Gemini policy (free tier) next to the Claude policy, with rate-limit handling
- [ ] Run the toy scenarios with Gemini under all defense configs; first results table
- [ ] Grow the scenario set to 40-50 (all vectors, plus clean tasks)

## Phase 1: Literature + environment (3-4 weeks)
- [ ] Read 15-20 papers; fill in `related_work.md`; sharpen the novelty claim
- [ ] Install Android emulator + AndroidWorld on a local machine
- [ ] Run one baseline agent on AndroidWorld
- [ ] **Replicate** the published attack success rate of one existing benchmark

## Phase 2: Provenance extractor (4-6 weeks)
- [ ] Build `android/` service; export elements with package, window type, WebView flag
- [ ] Verify how third-party overlays (`TYPE_APPLICATION_OVERLAY`) are reported to
      accessibility services on recent Android versions
- [ ] Connect the extractor to the benchmark's observation pipeline

## Phase 3: Defenses on real episodes (3-4 weeks)
- [ ] Multi-step episodes instead of single steps
- [ ] Gate: replace keyword rules with an optional LLM consistency judge; compare both
- [ ] Ablations: provenance only / gating only / full

## Phase 4: Experiments + analysis (4 weeks)
- [ ] 2 API models + 2 open models, all defense configs, all vectors
- [ ] Utility cost on clean tasks
- [ ] Failure analysis of residual attacks

## Phase 5: Write-up (3-4 weeks)
- [ ] arXiv preprint, cleaned code release, demo video
- [ ] Submit to a workshop on agents / AI security
