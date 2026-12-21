# Extended scientific domain adapters

The eight additional adapters use the shared ScientificSystem contract and return AdapterResult. They check metadata presence for selected node kinds; they do not validate scientific truth, clinical safety, or domain-specific mechanisms. Missing metadata produces warnings. Shared contract violations and domain mismatches are errors.

| Domain (registry key) | Example node kinds | Metadata checked |
|---|---|---|
| neuroscience | neuron, brain_region, neural_signal | species, measurement_method, spatial_scale |
| medicine | clinical_observation, clinical_model, patient_cohort | population, study_design, evidence_reference |
| astronomy | celestial_object, observation, orbit | reference_frame, observation_time, instrument |
| earth and environmental sciences | ecosystem, environmental_observation, climate_model | location, time_scale, measurement_method |
| economics | economic_model, market, economic_indicator | population, time_period, assumptions |
| cognitive science | cognitive_model, task, behavioral_observation | task_protocol, population, measurement_method |
| materials science | material, material_property, specimen | composition, measurement_conditions, measurement_method |
| information science | information_object, dataset, information_model | schema, provenance, version |

Use `validate_domain(system)` with the exact domain key above. Existing five adapters remain registered. For example, `ADAPTERS["neuroscience"]` selects the neuroscience adapter. These checks do not resolve identifiers, validate units, establish causality, certify clinical decisions, or replace independent expert review. Domain-specific schemas, evidence validation and cross-domain mappings remain future work. Do not use this metadata check as authorization for experiments or clinical decisions.
