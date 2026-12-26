# Agentic 3D Filmmaking & Procedural World Generation

This is the new primary development direction for Debatt-AI Movie Studio.
The existing Kaggle/Wan/LTX research is preserved as historical and optional
work, but this track does not use Kaggle, external AI APIs, GPU services or
paid compute. It explores editable, reusable 3D scenes rather than
generating each video shot from scratch.

## 3D-01: Blender CPU smoke test

The first milestone installs Blender from the Ubuntu 24.04 distribution's
package repository and invokes its Python API in background mode. It
creates one original cube, camera, light and material, renders a single
160×90 PNG with Cycles on CPU (2 threads, 8 samples), and validates
the PNG signature, dimensions and nonconstant pixels. The log records
the installed Blender version, elapsed render time and output size.
This is a software integration test, not a film or a performance benchmark.
The image is temporary and is not uploaded or committed.

The workflow runs on a standard public GitHub-hosted runner, for relevant
pull requests or manual dispatch, with a ten-minute job timeout and no
secrets, paid services, scheduled jobs, GPU allocation or media storage.
If the repository becomes private, the render job is skipped.
Ubuntu's installed package version is logged, not assumed or locked;
reproducible image/toolchain pinning is a later milestone.

Local reproduction with an existing Blender installation:

    blender --background --factory-startup --python-exit-code 1 --python movie_studio/blender_smoke.py -- --output /tmp/3d-01.png

Use a fresh output path; the script deliberately refuses overwrites.
No credentials or API keys are needed. Success is established only after
the workflow actually runs and passes.

## 3D-02: reusable procedural world – Aurora Outpost

The example [version 1 world manifest](../examples/aurora-outpost.world.json)
describes an original stylized science-fiction outpost through a stable
world ID, bounded seed, grid dimensions, spacing and building-height range.
The pure Python validator rejects unknown, duplicate, invalid or oversized
inputs. The seed produces stable object IDs and deterministic building
positions and heights; a canonical SHA-256 identifies the manifest.
This is geometry reproducibility, not a promise of bit-identical pixels
across Blender versions.

Blender builds the outpost from procedural primitives, with reusable
materials, amber windows, cyan beacons, a landing apron, lighting and an
establishing camera. The builder writes a new editable `world.blend`,
reopens it, checks the persisted manifest identity, object positions, sizes
and CPU settings, then renders and validates one 320×180 PNG. A JSON
report includes actual timings and object counts. Run locally:

    blender --background --factory-startup --python-exit-code 1 --python movie_studio/blender_world.py -- --manifest examples/aurora-outpost.world.json --output-dir /tmp/aurora-outpost

Choose a fresh output directory. It will contain `world.blend`,
`preview.png` and `report.json`. All geometry and materials are original;
no external assets, model downloads or credentials are required.
The manifest is designed for later agent-authored edits; it is not an
LLM integration or animation system yet.

Local verification on Blender 4.3.2: 12 buildings, 63 objects, 320×180
PNG, CPU render operation 0.529 s (single run, not a benchmark), saved
project 863,960 bytes. Four manifest unit tests passed. The GitHub CI
distribution may have a different Blender version and must pass independently.

The dedicated 3D-02 workflow runs only on relevant PR changes or manual
dispatch in a public repo. It uses a standard Ubuntu runner, 10-minute
job timeout, 3-minute render step, 2 CPU threads, 8 samples and no denoiser.
Outputs are temporary CI test files, not uploaded or committed.
No GPU, Kaggle, paid service, secrets, or scheduled rendering.

## Development roadmap

- 3D-02: reusable procedural environments and versioned scene descriptions (implemented; verify CI).
- 3D-03: original reusable 3D characters and materials.
- 3D-04: animation and continuity across shots.
- 3D-05: camera, lighting and editable timelines.
- 3D-06: bounded CPU rendering benchmarks.
- 3D-07: provider-independent rendering interface and approved compute evaluation.
- 3D-08: a coherent 60-second animated short as a research demonstrator.
- 3D-09: optional model-independent agent integration, including future GPT-Ada access if available and authorized.

Codex can author and revise Python scene scripts now; GPT-Ada access is not
assumed or required. No milestone beyond 3D-02 is implemented here.

## Cost and permitted use

GitHub Actions is used only for proportionate tests of this repository's
software, not as a general-purpose render farm. A free public standard
runner does not imply unlimited permitted film production. Before scaling
render duration or adding parallel jobs, assess resource requirements,
provider terms and the zero-cost constraint independently. Do not activate
paid services or bypass quotas. Preserve all earlier research and avoid
committing generated media or credentials.

- [GitHub Actions billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [GitHub additional product terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features)
- [OpenAI: Animating worlds](https://openai.com/index/animating-worlds/)
