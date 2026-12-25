# IMIA Ω Multidisciplinary Domain Research Handbook

**Audience:** interdisciplinary teams, domain scientists, engineers, data stewards, and scientific-adapter developers.

> A common data model is not a universal scientific theory. Shared structure must not erase units, causal assumptions, measurement models, ethical constraints, or field-specific standards.

## 1. Common domain-adapter contract

Every domain adapter should document:
1. Domain and intended use.
2. Entities and identifiers.
3. Quantities, dimensions, units, coordinate systems, and valid ranges.
4. Relationships and their semantics.
5. Measurement methods, calibration, uncertainty, and detection limits.
6. Model assumptions and known failure modes.
7. Data provenance, licenses, consent, and restrictions.
8. Validation rules and test oracles.
9. Supported methods and unsupported cases.
10. Safety, ethics, privacy, and human-review requirements.
11. Example, adversarial fixtures, and tests.
12. Versioning and compatibility policy.

A schema-valid record is not necessarily a scientifically valid observation.

## 2. Mathematics and computer science

**Objects:** propositions, variables, domains, functions, structures, algorithms, proofs, programs, datasets, and computational experiments.

**Metadata:** definitions, quantifiers, assumptions, coefficient domains, complexity, exactness, precision, toolchain, dependencies, and proof status.

**Validation:** Is the domain explicit? Is exact arithmetic required? Does computation cover the declared finite domain? Are numerical errors bounded? Does the formal statement match the intended claim? Are benchmark data independent?

**Common failure:** treating numerical agreement, benchmark performance, or formal compilation as proof of a broader claim.

## 3. Physics and astronomy

**Objects:** physical systems, fields, particles, astronomical sources, observables, instruments, and simulations.

**Metadata:** SI units, reference frames, coordinates, calibration, uncertainty, boundary and initial conditions, instrument response, model regime, and physical constants.

**Validation:** dimensional consistency; justified boundary conditions; calibrated instruments; declared approximations; separation of systematic and random uncertainty.

**Common failure:** mistaking numerical fit for physical explanation or extrapolating outside a validated regime.

## 4. Chemistry and materials science

**Objects:** substances, molecular structures, reactions, phases, materials, samples, instruments, and synthesis protocols.

**Metadata:** chemical identifiers, stoichiometry, purity, concentration, temperature, pressure, solvent, reaction conditions, batch, instrument, and safety classification.

**Validation:** valid structures and reaction balances; unambiguous units; recorded sample preparation; qualified safety review; distinction between prediction and measurement.

**Common failure:** inferring laboratory feasibility or safety from a model prediction alone.

## 5. Biology and life sciences

**Objects:** organisms, genes, regulatory elements, transcripts, proteins, metabolites, cells, tissues, populations, and ecosystems.

**Metadata:** species and strain, reference genome, assay, sample provenance, tissue, developmental stage, environment, batch, controls, replicates, and uncertainty.

**Validation:** correct organism/reference identifiers; batch effects and confounders; biological versus technical replicates; appropriate causal design; measured versus inferred multi-omic relationships.

**Common failure:** treating cross-scale correlations as established causal mechanisms.

## 6. Medicine and clinical research

**Objects:** study populations, interventions, comparators, outcomes, clinical measurements, protocols, and adverse events.

**Metadata:** eligibility criteria, endpoints, study design, registration, consent, ethics approval, de-identification, clinical setting, measurement schedule, and missingness.

**Validation:** approvals and consent; prespecified outcomes; confounding, selection bias, missing data; external validation; approved research role.

**Common failure:** presenting a research-support workflow as a clinical decision tool. IMIA is not a clinical decision system by default; any clinical use requires a separate regulatory, clinical, and safety pathway.

## 7. Engineering and manufacturing

**Objects:** components, assemblies, requirements, processes, machines, sensors, production lots, and quality measurements.

**Metadata:** units, tolerances, materials, revisions, CAD/BOM version, operating envelope, failure modes, calibration, process capability, and acceptance criteria.

**Validation:** synchronized revisions; explicit tolerances and measurement uncertainty; declared safety factors; simulation assumptions checked against physical tests; predeclared quality metrics.

**Common failure:** treating a digital-twin prediction as a verified physical production property.

## 8. Earth, climate, and environmental science

**Objects:** locations, sensors, ecosystems, climate variables, watersheds, species, and interventions.

**Metadata:** geospatial reference system, temporal resolution, calibration, sampling design, spatial coverage, missingness, uncertainty, and scenario assumptions.

**Validation:** consistent coordinates and time; representative sampling; observations separated from model outputs; visible uncertainty; justified causal attribution.

**Common failure:** confusing scenarios with observations or treating a regional result as globally representative.

## 9. Agriculture and food systems

**Objects:** farms, fields, soil profiles, crops, varieties, weather, seasons, irrigation, inputs, and management practices.

**Metadata:** field boundaries, soil sampling depth, texture, pH, organic matter, crop variety, planting date, weather station, irrigation, management history, and local constraints.

**Validation:** local soil/weather/crop/season context; observations separated from forecasts; recorded sampling locations and dates; local expert interpretation; economic and operational constraints.

**Common failure:** generalizing recommendations across farms or seasons without local validation. IMIA should support traceability, not replace growers, agronomists, extension services, or local institutions.

## 10. Economics and social sciences

**Objects:** people, organizations, policies, markets, treatments, outcomes, surveys, and administrative records.

**Metadata:** population, sampling frame, instrument, consent, treatment assignment, confounders, operational definitions, period, and missingness.

**Validation:** consistent constructs; representative sampling; justified causal identification; privacy and re-identification safeguards; uncertainty and subgroup limitations.

**Common failure:** treating observational association as causal effect or applying a model outside its evaluated population.

## 11. Cross-disciplinary translation

1. Preserve native identifiers and units.
2. Define explicit mappings and transformations.
3. Record mapping provenance and uncertainty.
4. Do not equate similarly named variables without semantic justification.
5. Keep incompatible assumptions visible.
6. Obtain domain-expert approval of interpretation.
7. Test with known cases and deliberate mismatch cases.

## 12. Universal research record

Record the question and scope; domain; entities and relationships; definitions, units, and constraints; observations and sources; model and method versions; assumptions and uncertainty; execution and configuration; evidence and validation; counterexamples and negative results; reviewer states; limitations and next steps.

## 13. Domain-adapter acceptance checklist

- [ ] Domain owner and intended use named.
- [ ] Entity and quantity semantics documented.
- [ ] Units and coordinate/time conventions explicit.
- [ ] Provenance and licensing recorded.
- [ ] Measurement uncertainty represented.
- [ ] Invalid and missing inputs tested.
- [ ] Adversarial and boundary cases tested.
- [ ] Domain validation distinguished from schema validation.
- [ ] Safety, ethics, and privacy restrictions documented.
- [ ] Unsupported claims and use cases listed.
- [ ] Version compatibility specified.
- [ ] Qualified domain reviewer has assessed the adapter.

**Core principle:** share the research workflow; preserve the scientific meaning of each discipline.
