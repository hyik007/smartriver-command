# License Rationale & Open-Source Compatibility

## Why SmartRiver Command Is Currently Proprietary (`All Rights Reserved`)

SmartRiver Command is published publicly on GitHub for **transparent technical inspection, academic grading, and reproducible local verification** — **not** under an OSI-approved open-source license (such as MIT or Apache-2.0) at this time.

We intentionally did **not** switch [`LICENSE`](./LICENSE) to MIT or Apache-2.0 silently for three concrete reasons:

1. **Co-Authorship & Academic Integrity (`CSIS3003 / CSIS3103`):**
   This project is jointly authored by **Law Hong Yik (`D250180B`)** and **Tan Chun Kiat (`D250184B`)** as a Southern University College Final Year Project. Changing the license to a permissive OSI license requires explicit joint written consent from both copyright holders after academic grading is finalized.
2. **Protection Against Unauthorized Commercial Cloning:**
   The authors wish to retain exclusive commercial and municipal-pilot rights to the hardware enclosure design (Rev 5.0), Pure MAX operational workflows, and custom-trained river weights while allowing examiners, employers, and researchers to inspect and run the code locally in Mock Hardware Mode.
3. **Upstream AGPL-3.0 Dependency Boundary (`ultralytics`):**
   The Python object-detection scripts in `ml/` depend on **Ultralytics YOLO11n** (`AGPL-3.0`). Claiming unrestricted permissive open-source reuse across the full repository while shipping an `AGPL-3.0` detector pipeline would create a license-compatibility conflict for downstream users. See [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md) for the full dependency-compatibility matrix.

---

## What Is Permitted vs. Not Permitted Today

| Activity | Permitted Today? | Notes |
|---|---|---|
| Reading source code, tests, architecture, and docs on GitHub | **Yes** | Public transparency for academic & technical review |
| Cloning locally to run `npm test`, `npm run build`, or `npm run dev:mock` for evaluation/verification | **Yes** | Strictly for personal inspection or academic grading |
| Citing the Pure MAX methodology or project in academic papers | **Yes** | Use [`CITATION.cff`](./CITATION.cff) |
| Forking for commercial reuse, SaaS re-hosting, or derivative products | **No** | Requires a signed Commercial License Agreement |
| Commercial or municipal field deployment | **No** | Contact Law Hong Yik (`+60 10-768 1707`) |
| Extracting or retraining on custom model weights / field datasets | **No** | Reserved under [`LICENSE`](./LICENSE) Section 3(d) |

---

## Path to a Future OSI-Approved License (V3.0 Option)

If both co-authors decide in the future to open-source the web platform (`src/`, `api/`, `tests/`) under **Apache-2.0** or **MIT**, the required checklist is:

1. Written joint sign-off from both copyright holders (**Law Hong Yik** and **Tan Chun Kiat**).
2. Confirm university IP policy clearance post-graduation.
3. Isolate or replace `ml/`'s `ultralytics` (`AGPL-3.0`) dependency with an **Apache-2.0** detector (e.g., **RT-DETR** or **ONNX Runtime** inference with permissively trained weights), or keep `ml/` in a separately licensed `AGPL-3.0` repository so there is zero license conflict.
4. Replace [`LICENSE`](./LICENSE) with the chosen SPDX license text and update [`CITATION.cff`](./CITATION.cff) and `package.json`.
