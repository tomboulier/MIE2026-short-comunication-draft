---
marp: true
theme: tosca
paginate: true
size: 16:9
footer: "MIE 2026 · Patient Blood Management monitoring"
---

<!-- _class: lead -->
<!-- _paginate: false -->
<!-- _footer: "" -->

# Monitoring adherence to PBM guidelines from a clinical data warehouse

## A case study

P.-A. Beaudoin · A. Godon · S. Marquet · **T. Boulier** · A. Moreau-Gaudry

<span class="small">Univ. Grenoble Alpes – TIMC (CNRS UMR 5525) · Grenoble Alpes University Hospital · Dept. of Anaesthesia and Intensive Care</span>

**MIE 2026 — Short Communication**

---

# Context & objective

**Patient Blood Management (PBM)** — evidence-based, multidisciplinary, built on three pillars:

- Detect & correct **preoperative anemia**
- Reduce **perioperative blood loss**
- Optimize **anemia tolerance**

Proven to reduce transfusions, **but adherence varies** across departments → continuous monitoring is needed.

In France, the **If-PBM** program funds centers and **requires dashboards** to track guideline adherence.

> **Objective:** produce quality reports from a graph-based clinical data warehouse (CDW).

---

# Methods

**Five PBM indicators**, computed quarterly (May 2023 – June 2025):

- Standardized preoperative check-ups
- Corrective treatment of anemia / iron deficiency
- Per- or postoperative transfusion rate
- Single-unit transfusion episodes
- Discharge with low hemoglobin

Across **three surgical specialties**: orthopedics, cardiology, gynecology.

Built on a **graph-based CDW** (PREDIMED) with **Talend-orchestrated Python pipelines** linking patients, transfusions, lab tests and surgical procedures.

---

![bg right:52% fit](figure.png)

# Results

Operational since **May 2023** — quarterly reports across 3 specialties.

- ~**353 surgeries/quarter** (ortho 170 · cardio 132 · gyneco 75)
- Preop check-ups: overall **40% → 80%**
- Orthopedics fastest (**~90%** by Aug 2023)
- Gynecology stays **< 60%**

**Take-home:** growth then stagnation → passive monitoring reaches its limits; a regional data warehouse will enable fully automated dashboards.

---

<!-- _class: closing -->
<!-- _paginate: false -->
<!-- _footer: "" -->

# Thank you

Targeted interventions are needed where adherence lags — especially **gynecology**.

Funded by the French **If-PBM** program.

P.-A. Beaudoin · A. Godon · S. Marquet · T. Boulier · A. Moreau-Gaudry

**Contact:** tboulier@chu-grenoble.fr

<span class="small">Godon A. et al., *Anaesth Crit Care Pain Med* 2024 · Cance C. et al., *Stud Health Technol Inform* (IOS Press) 2022</span>
